#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <linux/kvm.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/ioctl.h>
#include <sys/types.h>
#include <unistd.h>
int main(void) {
    int fd = open("/dev/kvm", O_RDWR | O_CLOEXEC);
    if (fd < 0) { perror("OPEN_/dev/kvm"); return 2; }
    int api = ioctl(fd, KVM_GET_API_VERSION, 0);
    printf("KVM_GET_API_VERSION=%d expected=%d\n",api,KVM_API_VERSION);
    if (api != KVM_API_VERSION) {close(fd); return 3;}
    printf("KVM_CHECK_EXTENSION begin IDs=0..511\n");
    for (int cap=0;cap<=511;cap++) {
        errno=0;
        int v=ioctl(fd,KVM_CHECK_EXTENSION,cap);
        printf("KVM_CAP_ID_%03d=%d errno=%d\n", cap,v,errno);
    }
    printf("KVM_CAP_IOEVENTFD(%d)=%d\n",KVM_CAP_IOEVENTFD,ioctl(fd,KVM_CHECK_EXTENSION,KVM_CAP_IOEVENTFD));
#ifdef KVM_CAP_IOEVENTFD_ANY_LENGTH
    printf("KVM_CAP_IOEVENTFD_ANY_LENGTH(%d)=%d\n",KVM_CAP_IOEVENTFD_ANY_LENGTH,ioctl(fd,KVM_CHECK_EXTENSION,KVM_CAP_IOEVENTFD_ANY_LENGTH));
#endif
    printf("KVM_CHECK_EXTENSION end\n");
    fflush(stdout);
    close(fd);
    return 0;
}
