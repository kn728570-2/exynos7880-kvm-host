#include <stdint.h>
#define REG32(p) (*(volatile uint32_t *)(uintptr_t)(p))
#define GICD 0x08000000ULL
#define GICC 0x08010000ULL
#define UART 0x09000000ULL
#define TIMER_PPI 27
#define UART_SPI 33
#define TXIM (1u << 5)
extern uint64_t guest_current_el;
volatile uint64_t irq_count;
volatile uint64_t timer_irq_count;
volatile uint64_t uart_irq_count;
volatile uint64_t unexpected_irq_count;
volatile uint64_t handler_mem_proof;
volatile uint64_t handler_intid;
volatile uint64_t sync_esr, sync_elr;
volatile uint64_t cntvct_start, cntvct_end, raw_cntfrq;
static void uart_raw(char c) { REG32(UART) = (uint32_t)(uint8_t)c; }
static void uart_string(const char *s) { while (*s) uart_raw(*s++); }
static void uart_hex(uint64_t n) {
    for(int shift=60;shift>=0;shift-=4) {
        uint32_t c=(n>>shift)&15;
        uart_raw((char)(c < 10 ? c+'0' : c-10+'a'));
    }
}
static void uart_dec(uint64_t n) {
    char buf[24]; int i=0;
    if(n==0){uart_raw('0');return;}
    while(n && i<23){buf[i++]=(char)('0'+n%10);n/=10;}
    while(i)uart_raw(buf[--i]);
}
static void emitval(const char *label,uint64_t val) {
    uart_string(label); uart_string("0x"); uart_hex(val); uart_string("\r\n");
}
static uint64_t mrs_cntfrq(void){uint64_t x;__asm__ volatile("mrs %0,cntfrq_el0":"=r"(x));return x;}
static uint64_t mrs_cntvct(void){uint64_t x;__asm__ volatile("isb; mrs %0,cntvct_el0":"=r"(x));return x;}
static uint64_t mrs_cntv_ctl(void){uint64_t x;__asm__ volatile("mrs %0,cntv_ctl_el0":"=r"(x));return x;}
static void cntv_disable(void){ __asm__ volatile("msr cntv_ctl_el0,%0; isb"::"r"(0ull):"memory"); }
static void cntv_program(uint32_t ticks){ __asm__ volatile("msr cntv_tval_el0,%0; msr cntv_ctl_el0,%1; isb"::"r"((uint64_t)ticks),"r"(1ull):"memory");}
static void gic_init(void) {
    REG32(GICD+0x000)=0;
    REG32(GICC+0x000)=0;
    REG32(GICC+0x004)=0xff;
    REG32(GICC+0x008)=0;
    REG32(GICD+0x080)=0; /* group 0, non-secure CPU interface */
    REG32(GICD+0x100)=1u<<TIMER_PPI;
    REG32(GICD+0x104)=1u<<(UART_SPI-32);
    /* Route SPI 33 to vCPU0. GICD_ITARGETSR8 covers SPI32..35. */
    REG32(GICD+0x820)=0x00000100u;
    REG32(GICD+0x420)=0x80808080u;
    REG32(GICD+0x000)=1;
    REG32(GICC+0x000)=1;
    __asm__ volatile("dsb sy; isb" ::: "memory");
}
void guest_irq_handler(void) {
    uint32_t iar=REG32(GICC+0x00c);
    uint32_t id=iar&0x3ff;
    irq_count++;
    handler_intid=id;
    if (id==TIMER_PPI) {
        cntv_disable();
        if(timer_irq_count==0) {
            timer_irq_count=1;
            handler_mem_proof=0xa5c01a5c01ULL;
            uart_string("A5_KVM_TIMER_IRQ_OK count=1\r\n");
        } else {timer_irq_count++;}
    } else if(id==UART_SPI){
        REG32(UART+0x044)=TXIM;
        REG32(UART+0x038)=0;
        if(uart_irq_count==0){
            uart_irq_count=1;
            handler_mem_proof=0x1a1e0c01ULL;
            uart_string("A5_KVM_IRQ_LINE_OK count=1 irq=");
            uart_dec(id);
            uart_string("\r\n");
        } else uart_irq_count++;
    } else {
        unexpected_irq_count++;
        uart_string("A5_IRQ_UNEXPECTED intid=");uart_dec(id);uart_string("\r\n");
    }
    REG32(GICC+0x010)=iar;
    __asm__ volatile("dsb sy; isb":::"memory");
}
void guest_sync_handler(uint64_t esr,uint64_t elr) {
    sync_esr=esr;sync_elr=elr;
    uart_string("A5_SYNC_EXCEPTION esr=0x");uart_hex(esr);
    uart_string(" elr=0x");uart_hex(elr);uart_string("\r\n");
    for(;;) __asm__ volatile("wfi");
}
static void counter_test(void) {
    uart_string("A5_KVM_GUEST_BEGIN mode=counter\r\n");
    emitval("CURRENT_EL=",guest_current_el);
    raw_cntfrq=mrs_cntfrq();emitval("CNTFRQ_EL0_RAW=",raw_cntfrq);
    cntvct_start=mrs_cntvct();
    for(volatile unsigned i=0;i<200000;i++){__asm__ volatile("nop");}
    cntvct_end=mrs_cntvct();
    emitval("CNTVCT_1=",cntvct_start);
    emitval("CNTVCT_2=",cntvct_end);
    uart_string("CNTVCT_MONOTONIC=");
    uart_string(cntvct_end>cntvct_start?"PASS\r\n":"FAIL\r\n");
    if(cntvct_end>cntvct_start)
        uart_string("A5_KVM_TIMER_COUNTER_OK\r\n");
}
int guest_main(void){
    counter_test();
#ifdef MODE_COUNTER
    return 0;
#elif defined(MODE_TIMER)
    uart_string("A5_KVM_GUEST_BEGIN mode=timer\r\n");
    gic_init();
    cntv_disable();
    uint64_t freq=raw_cntfrq ? raw_cntfrq : 26000000ULL;
    emitval("TIMER_PROGRAM_FREQ=",freq);
    uart_string(raw_cntfrq?"TIMER_DT_OVERRIDE=NONE\r\n":"TIMER_DT_OVERRIDE=NONE BARE_METAL_FALLBACK_26000000\r\n");
    cntv_program((uint32_t)(freq/20));
    __asm__ volatile("msr daifclr,#2; isb":::"memory");
    for(unsigned i=0;i<30000000 && timer_irq_count==0;i++) {
        if((i&255u)==0) __asm__ volatile("wfi");
    }
    __asm__ volatile("msr daifset,#2; isb":::"memory");
    emitval("TIMER_HANDLER_MEMORY_COUNT=",timer_irq_count);
    emitval("TIMER_HANDLER_MEMORY_PROOF=",handler_mem_proof);
    emitval("TIMER_HANDLER_INTID=",handler_intid);
    if(timer_irq_count==1 && handler_mem_proof==0xa5c01a5c01ULL) uart_string("A5_KVM_TIMER_GUEST_STATE_PASS\r\n");
    else uart_string("A5_KVM_TIMER_GUEST_STATE_FAIL\r\n");
#elif defined(MODE_IRQ)
    uart_string("A5_KVM_GUEST_BEGIN mode=ordinary_irq\r\n");
    gic_init();
    cntv_disable();
    uart_string("A5_UART_TXIM_ENABLE_PENDING\r\n");
    REG32(UART+0x044)=0x7ff;
    REG32(UART+0x038)=TXIM;
    __asm__ volatile("dsb sy; isb":::"memory");
    __asm__ volatile("msr daifclr,#2; isb":::"memory");
    /* Trigger TX interrupt only after CPU IRQ unmask; separate newline from marker. */
    uart_raw('\n');
    for(unsigned i=0;i<10000000 && uart_irq_count==0;i++) {
        if((i&255u)==0) __asm__ volatile("wfi");
    }
    __asm__ volatile("msr daifset,#2; isb":::"memory");
    emitval("IRQ_HANDLER_MEMORY_COUNT=",uart_irq_count);
    emitval("IRQ_HANDLER_MEMORY_PROOF=",handler_mem_proof);
    emitval("IRQ_HANDLER_INTID=",handler_intid);
    if(uart_irq_count==1 && handler_mem_proof==0x1a1e0c01ULL && handler_intid==UART_SPI)
        uart_string("A5_KVM_IRQ_LINE_GUEST_STATE_PASS\r\n");
    else uart_string("A5_KVM_IRQ_LINE_GUEST_STATE_FAIL\r\n");
#endif
    for(;;)__asm__ volatile("wfi");
}
