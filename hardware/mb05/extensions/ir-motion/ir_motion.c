#include "../../control/permit.h"
#define REG(addr) (*(volatile uint32_t *)(addr))
#define BIT(bit) (1u<<(bit))
#define PORTA 0x40020000u
#define PORTB 0x40020400u
#define PORTC 0x40020800u
#define CLOCK 0x40023800u
#define TIM2 0x40000000u
#define TIM4 0x40000800u
static volatile uint32_t ticks;
static struct control ctl;
static uint32_t permit_time, previous_command, edge_time, word;
static uint8_t primed, moving, last_level, stage, bit_count;
enum event { NONE, INVALID, STOP, GO };
void systick(void){ ++ticks; }
static enum event edge(int level, uint32_t micros){
    if(level==last_level) return NONE;
    uint32_t elapsed=micros-edge_time; edge_time=micros;last_level=(uint8_t)level;
    if(level && elapsed>=8000 && elapsed<=10000){stage=1;bit_count=0;word=0;return NONE;}
    if(!stage) return NONE;
    if(stage==1 && !level && elapsed>=3800 && elapsed<=5200){stage=2;return NONE;}
    if(stage==2 && level && elapsed>=330 && elapsed<=820){stage=3;return NONE;}
    if(stage==3 && !level){
        if(elapsed>=1250 && elapsed<=2050) word|=1u<<bit_count;
        else if(elapsed<330 || elapsed>840){stage=0;return INVALID;}
        stage=(++bit_count==32)?4:2;return NONE;
    }
    if(stage==4 && level && elapsed>=330 && elapsed<=820){
        stage=0;
        if((uint16_t)word!=0xCB34 || (((word>>16)^ (word>>24))&255)!=255)return INVALID;
        unsigned cmd=(word>>16)&255;
        return cmd==0x10?STOP:cmd==0x11?GO:INVALID;
    }
    stage=0;return INVALID;
}
static void stop_motion(void){lock(&ctl);moving=primed=0;}
static void handle(enum event event,uint32_t now,int ready){
    if(!ready || event==INVALID){stop_motion();return;}
    if(event==STOP){stop_motion();primed=1;permit_time=now;return;}
    if(primed && now-permit_time>2000)primed=0;
    if(moving && (now-previous_command>165 || (ctl.phase==RUN && now-ctl.since>=1000)))stop_motion();
    if(event!=GO)return;
    if(!moving && !primed)return;
    if(!moving){
        quality(&ctl,now,100);command(&ctl,now,172,172,992,ready);
        command(&ctl,now,1811,172,992,ready);primed=0;moving=ctl.phase==SETUP;
    }else{
        quality(&ctl,now,100);
        command(&ctl,now,1811,ctl.phase==RUN?800u:172u,992,ready);
    }
    previous_command=now;
}
static void gpio(struct pins pins){
    unsigned mask=BIT(10)|BIT(12)|BIT(13)|BIT(15)|BIT(5);
    unsigned bits=(pins.hold<<10)|(pins.power<<12)|(pins.signal<<13)|(pins.clock_power<<15)|(pins.clock_pwm<<5);
    REG(PORTB+24)=bits|((mask^bits)<<16);
}
static void mode(uint32_t port, unsigned pin,unsigned value){
    REG(port)=(REG(port)&~(3u<<(2*pin)))|(value<<(2*pin));
}
extern unsigned long _zero_start,_zero_end,_stack_top;
void reset(void){
    for(unsigned long *ptr=&_zero_start;ptr<&_zero_end;ptr++) *ptr=0;
    REG(CLOCK+48)|=7;REG(CLOCK+64)|=BIT(0)|BIT(2);(void)REG(CLOCK+64);
    gpio((struct pins){0});
    REG(PORTB+12)=(REG(PORTB+12)&~(3u<<18))|BIT(18);
    REG(PORTA+12)=(REG(PORTA+12)&~(3u<<6))|BIT(6);
    mode(PORTB,9,0);mode(PORTA,3,0);
    const unsigned outputs[]={5,10,12,13,15};
    for(unsigned idx=0;idx<5;idx++) mode(PORTB,outputs[idx],1);
    REG(PORTB+32)=(REG(PORTB+32)&0x00ffffffu)|(2u<<24)|(2u<<28);
    mode(PORTB,6,2);mode(PORTB,7,2);
    REG(TIM4+40)=15;REG(TIM4+44)=19999;REG(TIM4+24)=(6u<<4)|BIT(3)|(6u<<12)|BIT(11);
    REG(TIM4+52)=0;REG(TIM4+56)=0;REG(TIM4+32)=BIT(0)|BIT(4);REG(TIM4+20)=1;REG(TIM4)=BIT(7)|1;
    REG(TIM2+40)=15;REG(TIM2+44)=0xffffffffu;REG(TIM2+20)=1;REG(TIM2)=1;
    REG(0xe000e014u)=15999;REG(0xe000e018u)=0;REG(0xe000e010u)=7;
    REG(0x40003000u)=0xcccc;REG(0x40003000u)=0x5555;REG(0x40003004u)=0;REG(0x40003008u)=1000;
    while(REG(0x4000300cu)&3u){}
    int strapped=!(REG(PORTB+16)&BIT(9));last_level=!!(REG(PORTA+16)&BIT(3));
    edge_time=REG(TIM2+36);uint32_t previous_tick=~0u;
    for(;;){
        uint32_t now=ticks,port_b=REG(PORTB+16),port_a=REG(PORTA+16);
        if(port_b&BIT(9))strapped=0;
        int ready=strapped && now>=20 && (port_b&BIT(14)) && (port_b&BIT(1));
        enum event event=edge(!!(port_a&BIT(3)),REG(TIM2+36));
        if(now==previous_tick && event==NONE && ready)continue;
        if(now!=previous_tick) REG(0x40003000u)=0xaaaa;
        previous_tick=now;
        handle(event,now,ready);
        struct pins pins=step(&ctl,now,ready,!!(REG(PORTC+16)&BIT(13)),!!(port_a&BIT(12)));
        if(moving && ctl.phase==LOCKED)stop_motion();
        gpio(pins);
        REG(TIM4+52)=pins.waveform?pulse(&ctl,now,1):0;
        REG(TIM4+56)=pins.waveform?pulse(&ctl,now,-1):0;
    }
}
void fault(void){gpio((struct pins){0});for(;;){}}
__attribute__((section(".vectors"),used)) const uintptr_t vectors[16]={
    (uintptr_t)&_stack_top,(uintptr_t)reset,(uintptr_t)fault,(uintptr_t)fault,(uintptr_t)fault,
    (uintptr_t)fault,(uintptr_t)fault,0,0,0,0,(uintptr_t)fault,(uintptr_t)fault,0,(uintptr_t)fault,(uintptr_t)systick
};
