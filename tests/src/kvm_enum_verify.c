#include <stdio.h>
#include <linux/kvm.h>
int main(void){
 printf("KVM_DEV_TYPE_ARM_VGIC_V2=%d\n",(int)KVM_DEV_TYPE_ARM_VGIC_V2);
 printf("KVM_DEV_TYPE_ARM_VGIC_V3=%d\n",(int)KVM_DEV_TYPE_ARM_VGIC_V3);
 printf("KVM_CAP_IRQFD=%d\n",(int)KVM_CAP_IRQFD);
 printf("KVM_CAP_ARM_USER_IRQ=%d\n",(int)KVM_CAP_ARM_USER_IRQ);
 printf("KVM_CAP_IOEVENTFD=%d\n",(int)KVM_CAP_IOEVENTFD);
 return 0;
}
