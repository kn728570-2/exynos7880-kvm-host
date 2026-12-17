#include <stdint.h>
#include "sealed_expected_vectors.h"
#define REG32(addr) (*(volatile uint32_t *)(uintptr_t)(addr))
#define UART 0x09000000ULL
extern uint64_t guest_current_el;
extern void crypto_aes128(const void*,const void*,void*);
extern void crypto_sha256h_fixed(const void*,const void*,const void*,void*);
extern void crypto_sha256su0_fixed(const void*,const void*,void*);
extern void crypto_pmull64_fixed(const void*,const void*,void*);
extern void crypto_trigger_undefined(void);
volatile uint64_t neg_control_handler_count=0, exception_count=0, last_esr=0,last_elr=0;
static void putc(char c){REG32(UART)=(uint32_t)(unsigned char)c;}
static void puts_(const char *s){while(*s)putc(*s++);}
static void hex64(uint64_t val){for(int n=60;n>=0;n-=4){unsigned d=(val>>n)&15;putc((char)(d<10?'0'+d:'a'+d-10));}}
static void hex32(uint32_t val){for(int n=28;n>=0;n-=4){unsigned d=(val>>n)&15;putc((char)(d<10?'0'+d:'a'+d-10));}}
static void hexbytes(const unsigned char *p,unsigned len){for(unsigned i=0;i<len;i++){unsigned v=p[i];putc("0123456789abcdef"[v>>4]);putc("0123456789abcdef"[v&15]);}}
static int cmem(const void *aa,const void *bb,unsigned n) {
 const unsigned char *a=aa,*b=bb;
 for(unsigned i=0;i<n;i++)if(a[i]!=b[i])return 0;
 return 1;
}
void guest_irq_handler(void) {
 puts_("A5_CRYPTO_UNEXPECTED_IRQ\r\n");
 for(;;)__asm__ volatile("wfi");
}
void guest_sync_handler(uint64_t esr,uint64_t elr) {
 exception_count++;last_esr=esr;last_elr=elr;
#ifdef MODE_NEGATIVE
 if (((esr>>26)&0x3f)==0 && neg_control_handler_count==0) {
   neg_control_handler_count++;
   __asm__ volatile("msr elr_el1,%0; isb"::"r"(elr+4):"memory");
   return;
 }
#endif
 puts_("A5_CRYPTO_UNEXPECTED_SYNC esr=");
 hex64(esr);
 puts_(" elr=");
 hex64(elr);puts_("\r\n");
 for(;;)__asm__ volatile("wfi");
}
static uint64_t isar0(void) {uint64_t v;__asm__ volatile("mrs %0,id_aa64isar0_el1":"=r"(v));return v;}
volatile unsigned char out_aes[16] __attribute__((aligned(16)));
volatile uint32_t out_sha_h[4] __attribute__((aligned(16)));
volatile uint32_t out_sha_su[4] __attribute__((aligned(16)));
volatile uint64_t out_pmull[2] __attribute__((aligned(16)));
int guest_main(void) {
 puts_("A5_KVM_CRYPTO_GUEST_BEGIN\r\nCURRENT_EL=0x");hex64(guest_current_el);puts_("\r\n");
 uint64_t isar=isar0();
 puts_("ID_AA64ISAR0_EL1_RAW=0x");hex64(isar);puts_("\r\n");
 puts_("ID_AA64ISAR0_AES_FIELD=0x");hex32((isar>>4)&15);puts_("\r\n");
 puts_("ID_AA64ISAR0_SHA2_FIELD=0x");hex32((isar>>12)&15);puts_("\r\n");
 int aes=0,sha=0,pmull=0;
#if defined(MODE_AES) || defined(MODE_COMBINED)
 crypto_aes128(aes_plain,aes_round_keys,(void*)out_aes);
 puts_("AES_INPUT=");hexbytes(aes_plain,16);puts_("\r\n");
 puts_("AES_EXPECTED=");hexbytes(aes_expected,16);puts_("\r\n");
 puts_("AES_ACTUAL=");hexbytes((const void*)out_aes,16);puts_("\r\n");
 aes=cmem((const void*)out_aes,aes_expected,16);
 puts_(aes?"A5_KVM_AES_EXTENSION_OK\r\n":"A5_KVM_AES_EXTENSION_FAIL\r\n");
#endif
#if defined(MODE_SHA) || defined(MODE_COMBINED)
 crypto_sha256h_fixed(sha_h_initial,sha_h_efgh,sha_h_wk,(void*)out_sha_h);
 crypto_sha256su0_fixed(sha_su_initial,sha_su_next,(void*)out_sha_su);
 puts_("SHA256H_ACTUAL=");hexbytes((const void*)out_sha_h,16);puts_("\r\n");
 puts_("SHA256H_EXPECTED=");hexbytes((const void*)sha_h_expected,16);puts_("\r\n");
 puts_("SHA256SU0_ACTUAL=");hexbytes((const void*)out_sha_su,16);puts_("\r\n");
 puts_("SHA256SU0_EXPECTED=");hexbytes((const void*)sha_su_expected,16);puts_("\r\n");
 sha=cmem((const void*)out_sha_h,sha_h_expected,16)&&cmem((const void*)out_sha_su,sha_su_expected,16);
 puts_(sha?"A5_KVM_SHA256_EXTENSION_OK\r\n":"A5_KVM_SHA256_EXTENSION_FAIL\r\n");
#endif
#if defined(MODE_PMULL) || defined(MODE_COMBINED)
 crypto_pmull64_fixed(&pmull_a,&pmull_b,(void*)out_pmull);
 puts_("PMULL_ACTUAL=");hexbytes((const void*)out_pmull,16);puts_("\r\n");
 puts_("PMULL_EXPECTED=");hexbytes((const void*)pmull_expected,16);puts_("\r\n");
 pmull=cmem((const void*)out_pmull,pmull_expected,16);
 puts_(pmull?"A5_KVM_PMULL_EXTENSION_OK\r\n":"A5_KVM_PMULL_EXTENSION_FAIL\r\n");
#endif
#if defined(MODE_NEGATIVE)
 puts_("A5_KVM_NEGCTRL_BEFORE_UNDEFINED\r\n");
 crypto_trigger_undefined();
 puts_("NEGCTRL_EXPECTED_EXCEPTION_COUNT=0x");hex64(neg_control_handler_count);puts_("\r\n");
 puts_("NEGCTRL_ESR=0x");hex64(last_esr);puts_("\r\n");
 if(neg_control_handler_count==1 && exception_count==1 && ((last_esr>>26)&0x3f)==0)
      puts_("A5_KVM_NEGCTRL_UNDEF_CAUGHT\r\n");
 else puts_("A5_KVM_NEGCTRL_FAIL\r\n");
#endif
#if defined(MODE_COMBINED)
 if(aes&&sha&&pmull&&exception_count==0)
     puts_("A5_KVM_ARMV8_CRYPTO_OK aes=PASS sha256=PASS pmull=PASS\r\n");
 else puts_("A5_KVM_ARMV8_CRYPTO_FAIL\r\n");
#endif
 for(;;) __asm__ volatile("wfi");
}
