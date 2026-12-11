#define _GNU_SOURCE
#include <sched.h>
#include <sys/prctl.h>
#include <sys/wait.h>
#include <unistd.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <fcntl.h>
#include <gem5/m5ops.h>

static int simulated, marker_fd=-1;
static void mark(int id,int round) {
    char text[96]; int n=snprintf(text,sizeof(text),"S2A domain=%d pid=%d round=%d\n",id,getpid(),round);
    if(marker_fd>=0 && write(marker_fd,text,n)!=n) _exit(8);
    if(simulated)m5_work_begin(100+id,round);
}
__attribute__((noinline)) uint64_t domain_a(uint64_t x) {
    for(unsigned i=0;i<64;i++) { if(x&1)x=x*3+1;else x=(x>>1)+7; }return x;
}
__attribute__((noinline)) uint64_t domain_b(uint64_t x) {
    for(unsigned i=0;i<64;i++) { if(x&2)x=x*5+3;else x=(x>>1)+11; }return x;
}
int main(int argc,char **argv) {
    simulated=argc>1 && !strcmp(argv[1],"gem5");
    cpu_set_t allowed,one; CPU_ZERO(&allowed);
    if(sched_getaffinity(0,sizeof(allowed),&allowed))return 2;
    int cpu=0;while(cpu<CPU_SETSIZE&&!CPU_ISSET(cpu,&allowed))cpu++;
    CPU_ZERO(&one);CPU_SET(cpu,&one);if(sched_setaffinity(0,sizeof(one),&one))return 3;
    setvbuf(stdout,NULL,_IONBF,0);
    marker_fd=open("/sys/kernel/debug/tracing/trace_marker",O_WRONLY);
    int ab[2],ba[2];if(pipe(ab)||pipe(ba))return 4;
    pid_t child=fork();if(child<0)return 5;
    int id=child==0,rx=id?ab[0]:ba[0],tx=id?ba[1]:ab[1];
    prctl(PR_SET_NAME,id?"s2a-B":"s2a-A",0,0,0);
    printf("S2A_ID domain=%d pid=%d ppid=%d cpu=%d function=%p\n",id,getpid(),getppid(),sched_getcpu(),id?(void*)domain_b:(void*)domain_a);
    uint64_t sum=0; char token='x';
    for(int r=0;r<6;r++) {
        if((id||r) && read(rx,&token,1)!=1)return 6;
        mark(id,r);
        sum+=id?domain_b(r+17):domain_a(r+17);
        if(simulated)m5_work_end(100+id,r);
        printf("S2A_TURN domain=%d round=%d sum=%llu\n",id,r,(unsigned long long)sum);
        if(write(tx,&token,1)!=1)return 7;
    }
    printf("S2A_DONE domain=%d sum=%llu\n",id,(unsigned long long)sum);
    if(id)_exit(0);
    int status;waitpid(child,&status,0);
    if(status)return 9;
    printf("S2A_SUCCESS turns=12\n");
    return 0;
}
