#ifndef BUTTERFLY_PERMIT_H
#define BUTTERFLY_PERMIT_H
#include <stdint.h>
enum phase { LOCKED, SETUP, POWER_EDGE, WAIT_RAIL, PWM_EDGE, WAIT_FEEDBACK, RUN };
struct control {
    enum phase phase;
    uint32_t since, last_frame, last_lq, good_since;
    uint8_t low_seen, arm, rc_ok, link_ok, rail_seen;
    uint16_t throttle, steer;
};
struct pins { uint8_t hold, power, signal, clock_power, clock_pwm, waveform; };
static void lock(struct control *ctl) {
    ctl->phase=LOCKED; ctl->low_seen=0; ctl->rail_seen=0; ctl->rc_ok=0;
}
static void quality(struct control *ctl, uint32_t now, unsigned percent) {
    if (now-ctl->last_lq>500) lock(ctl);
    ctl->link_ok=percent>0 && percent<=100; ctl->last_lq=now;
    if (!ctl->link_ok) lock(ctl);
}
static void command(struct control *ctl, uint32_t now, unsigned arm, unsigned throttle, unsigned steer, int ready) {
    if (now-ctl->last_frame>250) lock(ctl);
    if (arm<172 || arm>1811 || throttle<172 || throttle>1811 || steer<172 || steer>1811) { lock(ctl); return; }
    if (!ready || !ctl->link_ok || now-ctl->last_lq>500) { lock(ctl); return; }
    ctl->arm=arm>1400; ctl->throttle=throttle; ctl->steer=steer;
    ctl->last_frame=now; ctl->rc_ok=1;
    if (arm<600) { lock(ctl); ctl->low_seen=throttle<=240; }
    else if (ctl->phase==LOCKED) {
        if (ctl->low_seen && ctl->arm && throttle<=240) { ctl->phase=SETUP; ctl->since=now; }
        ctl->low_seen=0;
    } else if (!ctl->arm) lock(ctl);
}
static struct pins step(struct control *ctl, uint32_t now, int ready, int rail, int feedback) {
    if (!ready || !ctl->link_ok || now-ctl->last_lq>500 || now-ctl->last_frame>250 ||
        (ctl->phase!=LOCKED && !ctl->rc_ok)) lock(ctl);
    if (ctl->phase!=LOCKED && ctl->phase<RUN && ctl->throttle>240) lock(ctl);
    uint32_t age=now-ctl->since;
    switch(ctl->phase){
    case SETUP: if(feedback || rail) lock(ctl); else if(age>=1){ctl->phase=POWER_EDGE;ctl->since=now;} break;
    case POWER_EDGE: if(age>=1){ctl->phase=WAIT_RAIL;ctl->since=now;} break;
    case WAIT_RAIL:
        if(age>=40 || feedback) {lock(ctl); break;}
        if(!rail) ctl->rail_seen=0;
        else if(!ctl->rail_seen) {ctl->good_since=now;ctl->rail_seen=1;}
        else if(now-ctl->good_since>=5) {ctl->phase=PWM_EDGE;ctl->since=now;}
        break;
    case PWM_EDGE: if(!rail) lock(ctl); else if(age>=1){ctl->phase=WAIT_FEEDBACK;ctl->since=now;} break;
    case WAIT_FEEDBACK: if(!rail || age>=5) lock(ctl); else if(feedback) {ctl->phase=RUN;ctl->since=now;} break;
    case RUN: if(!rail || !feedback || age>=3000) lock(ctl); break;
    default: break;
    }
    return (struct pins){ctl->phase!=LOCKED,ctl->phase!=LOCKED,ctl->phase!=LOCKED,ctl->phase==POWER_EDGE,ctl->phase==PWM_EDGE,ctl->phase==RUN};
}
static unsigned pulse(const struct control *ctl,uint32_t now,int sign){
    uint32_t phase=(now-ctl->since)%1000;
    int triangle=phase<250?(int)phase:phase<750?500-(int)phase:(int)phase-1000;
    int trim=((int)ctl->steer-992)*8/820;
    return (unsigned)(1520+sign*(triangle*32*((int)ctl->throttle-172)/1639/250+trim));
}
#endif
