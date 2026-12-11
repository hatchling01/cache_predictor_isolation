#define _GNU_SOURCE
#include <sched.h>
#include <sys/prctl.h>
#include <sys/wait.h>
#include <unistd.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <fcntl.h>
#include <string.h>
#include <gem5/m5ops.h>
extern uint64_t unit_A(uint64_t,uint64_t),unit_B(uint64_t,uint64_t),unit_C(uint64_t,uint64_t),unit_D(uint64_t,uint64_t);
static int simulated,fd;
static void mark(const char *phase,int d,unsigned turn) {
    if(fd<0)return;
    char b[128];int n=snprintf(b,sizeof(b),"S2C_%s domain=%d pid=%d turn=%u\n",phase,d,getpid(),turn);
    if(write(fd,b,n)!=n)_exit(20);
}
static void begin(unsigned id,unsigned t){if(simulated)m5_work_begin(id,t);}
static void end(unsigned id,unsigned t){if(simulated)m5_work_end(id,t);}
int main(int argc,char **argv){
    if(argc!=8)return 2;
    int condition=argv[1][0]-'A';unsigned interval=strtoul(argv[2],0,0),total=strtoul(argv[3],0,0),seed=strtoul(argv[4],0,0),warm=strtoul(argv[5],0,0);
    simulated=!strcmp(argv[6],"gem5");int windows=atoi(argv[7]);
    if(condition<0||condition>3||!interval||!total||total%interval)return 3;
    uint64_t(*fn)(uint64_t,uint64_t)=condition==0?unit_A:condition==1?unit_B:condition==2?unit_C:unit_D;
    cpu_set_t allowed,one;CPU_ZERO(&allowed);if(sched_getaffinity(0,sizeof(allowed),&allowed))return 4;
    int cpu=0;while(cpu<CPU_SETSIZE&&!CPU_ISSET(cpu,&allowed))++cpu;
    CPU_ZERO(&one);CPU_SET(cpu,&one);if(sched_setaffinity(0,sizeof(one),&one))return 5;
    setvbuf(stdout,NULL,_IONBF,0);fd=open("/sys/kernel/debug/tracing/trace_marker",O_WRONLY);
    int ab[2],ba[2];if(pipe(ab)||pipe(ba))return 6;
    pid_t child=fork();if(child<0)return 7;int d=child==0,rx=d?ab[0]:ba[0],tx=d?ba[1]:ab[1];char token='x';
    prctl(PR_SET_NAME,d?"s2c-B":"s2c-A",0,0,0);
    printf("S2C_ID domain=%d pid=%d cpu=%d function=%p\n",d,getpid(),sched_getcpu(),fn);
    if(d&&read(rx,&token,1)!=1)return 8;
    mark("REG",d,0);begin(100+d,0);end(100+d,0);if(write(tx,&token,1)!=1)return 9;
    if(!d&&read(rx,&token,1)!=1)return 10; // both registered before warm-up
    if(d&&read(rx,&token,1)!=1)return 11;
    uint64_t state=condition==2?((seed+4093*d)%8191)+1:2ULL*(seed+d)+1;
    uint64_t warmstate=state,pattern=d^(seed&1);
    mark("WARM",d,0);begin(300+d,0);for(unsigned j=0;j<warm;++j)warmstate=fn(warmstate,pattern);end(300+d,0);
    printf("S2C_WARM domain=%d units=%u value=%llu\n",d,warm,(unsigned long long)warmstate);
    if(write(tx,&token,1)!=1)return 12;
    unsigned turns=total/interval;
    for(unsigned t=0;t<turns;++t){
        if(read(rx,&token,1)!=1)return 13;
        mark("TURN",d,t);begin(200+d,t);
        unsigned chunks=windows&&(t==0||t+1==turns)?4:1;
        for(unsigned w=0;w<chunks;++w){
            unsigned count=interval/chunks+(w<interval%chunks);
            if(chunks>1)begin(500+10*d+w,t);
            for(unsigned j=0;j<count;++j)state=fn(state,pattern);
            if(chunks>1)end(500+10*d+w,t);
        }
        end(200+d,t);if(!(d&&t+1==turns)&&write(tx,&token,1)!=1)return 14;
    }
    printf("S2C_DONE domain=%d units=%u turns=%u value=%llu\n",d,total,turns,(unsigned long long)state);
    if(d){
        if(write(tx,&token,1)!=1)return 16;
        if(simulated){if(read(rx,&token,1)!=1)return 17;return 18;}
        _exit(0);
    }
    if(simulated){
        if(read(rx,&token,1)!=1)return 19;
        begin(900,0);
        int control=open("/sys/kernel/debug/tracing/tracing_on",O_WRONLY);
        if(control<0||write(control,"0",1)!=1)return 21;close(control);
        int trace=open("/sys/kernel/debug/tracing/trace",O_RDONLY);
        if(trace<0)return 22;
        char buffer[32768];ssize_t got;uint64_t offset=0;
        while((got=read(trace,buffer,sizeof(buffer)))>0){
            if(m5_write_file(buffer,got,offset,"scheduler.txt")!=(uint64_t)got)return 23;
            offset+=got;
        }
        if(got<0)return 24;
        close(trace);printf("S2C_SUCCESS scheduler_bytes=%llu\n",(unsigned long long)offset);
        m5_exit(0);return 25;
    }
    int status;if(waitpid(child,&status,0)<0||status)return 15;
    printf("S2C_SUCCESS\n");return 0;
}
