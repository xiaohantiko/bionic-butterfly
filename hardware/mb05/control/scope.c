#include "receiver.h"
#define REG(addr) (*(volatile uint32_t *)(addr))
#define BIT(bit) (1u<<(bit))
#define APB2 0x40023844u
#define PORTA 0x40020000u
#define PORTB 0x40020400u
#define PORTC 0x40020800u
#define UART 0x40011000u
#define TIMER 0x40000800u
static volatile uint32_t ticks;
static struct control controller;
static struct receiver decoder;
void systick(void){++ticks;}
static void set_mode(uint32_t port, unsigned pin, unsigned mode){
    REG(port)=(REG(port)&~(3u<<(2*pin)))|(mode<<(2*pin));
}
static void alt(uint32_t port,unsigned pin,unsigned function){
    unsigned offset=port+32+4*(pin/8),shift=4*(pin%8);
    REG(offset)=(REG(offset)&~(15u<<shift))|(function<<shift);set_mode(port,pin,2);
}
#ifdef MB05_BENCH_TELEMETRY
#include "../extensions/telemetry/tx.h"
#endif
static void gpio_outputs(struct pins pins){
    unsigned mask=BIT(10)|BIT(12)|BIT(13)|BIT(15)|BIT(5);
    unsigned bits=(pins.hold<<10)|(pins.power<<12)|(pins.signal<<13)|(pins.clock_power<<15)|(pins.clock_pwm<<5);
    REG(PORTB+24)=bits|((mask^bits)<<16);
}
static void setup(void){
    REG(0x40023830u)|=7;REG(0x40023840u)|=BIT(2);REG(APB2)|=BIT(4);
    (void)REG(APB2);
    gpio_outputs((struct pins){0});
    const unsigned outputs[]={5,10,12,13,15};
    for(unsigned i=0;i<5;i++) set_mode(PORTB,outputs[i],1);
    alt(PORTA,10,7);alt(PORTB,6,2);alt(PORTB,7,2);
    REG(UART+8)=38;REG(UART+12)=BIT(13)|BIT(2);
#ifdef MB05_BENCH_TELEMETRY
    log_setup();
#endif
    REG(TIMER+40)=15; REG(TIMER+44)=19999;
    REG(TIMER+24)=(6u<<4)|BIT(3)|(6u<<12)|BIT(11);
    REG(TIMER+52)=0; REG(TIMER+56)=0;REG(TIMER+32)=BIT(0)|BIT(4);
    REG(TIMER+20)=1;REG(TIMER)=BIT(7)|1;
    REG(0xe000e014u)=15999;REG(0xe000e018u)=0;REG(0xe000e010u)=7;
    REG(0x40003000u)=0xcccc;REG(0x40003000u)=0x5555;REG(0x40003004u)=0;REG(0x40003008u)=1000;
    while(REG(0x4000300cu)&3u) {}
    REG(0x40003000u)=0xaaaa;
}
extern unsigned long _zero_start, _zero_end, _stack_top;
void reset(void){
    for(unsigned long *ptr=&_zero_start;ptr<&_zero_end;ptr++) *ptr=0;
    setup();uint32_t last=~0u;
    for(;;){
        int ready=!!(REG(PORTB+16)&BIT(1)) && !!(REG(PORTB+16)&BIT(14));
        uint32_t now=ticks,status=REG(UART);
        if(status&15u){(void)REG(UART+4);decoder.count=0;lock(&controller);gpio_outputs((struct pins){0});}
        else if(status&BIT(5))receive(&decoder,&controller,now,REG(UART+4)&255,ready);
#ifdef MB05_BENCH_TELEMETRY
        log_transmit_byte();
#endif
        if(now==last && controller.phase!=LOCKED) continue;
        last=now;
        int rail_ok=!!(REG(PORTC+16)&BIT(13));
        struct pins pins=step(&controller,now,ready,rail_ok,!!(REG(PORTA+16)&BIT(12)));
        gpio_outputs(pins);
        REG(TIMER+52)=pins.waveform?pulse(&controller,now,1):0;
        REG(TIMER+56)=pins.waveform?pulse(&controller,now,-1):0;
#ifdef MB05_BENCH_TELEMETRY
        log_sample(now,pins.waveform,rail_ok);
#endif
        REG(0x40003000u)=0xaaaa;
    }
}
void fault(void){gpio_outputs((struct pins){0});for(;;){}}
__attribute__((section(".vectors"),used)) const uintptr_t vectors[16]={
    (uintptr_t)&_stack_top,(uintptr_t)reset,(uintptr_t)fault,(uintptr_t)fault,
    (uintptr_t)fault,(uintptr_t)fault,(uintptr_t)fault,0,0,0,0,(uintptr_t)fault,
    (uintptr_t)fault,0,(uintptr_t)fault,(uintptr_t)systick
};
