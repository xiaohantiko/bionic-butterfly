#include "permit.h"
struct receiver { unsigned count,total; uint8_t bytes[64]; };
static unsigned channel(const uint8_t *payload, unsigned index){
    unsigned bit=index*11, pos=bit/8;
    unsigned word=payload[pos]|((unsigned)payload[pos+1]<<8)|((unsigned)payload[pos+2]<<16);
    return (word>>(bit%8))&2047;
}
static void receive(struct receiver *rx,struct control *ctl,uint32_t now,unsigned byte,int ready){
    if(rx->count==0 && byte!=0xc8) return;
    if(rx->count==1){
        if(byte<2 || byte>62){rx->count=byte==0xc8;return;}
        rx->total=byte+2;
    }
    rx->bytes[rx->count++]=(uint8_t)byte;
    if(rx->count<2 || rx->count<rx->total) return;
    unsigned crc=0;
    for(unsigned index=2;index+1<rx->total;index++){
        crc^=rx->bytes[index];
        for(unsigned bit=0;bit<8;bit++) crc=((crc<<1)^((crc&128)?213:0))&255;
    }
    rx->count=0;
    if(crc!=rx->bytes[rx->total-1]) return;
    if(rx->bytes[2]==0x14 && rx->total==14) quality(ctl,now,rx->bytes[5]);
    if(rx->bytes[2]==0x16 && rx->total==26){
        const uint8_t *payload=&rx->bytes[3];
        command(ctl,now,channel(payload,4),channel(payload,2),channel(payload,3),ready);
    }
}
