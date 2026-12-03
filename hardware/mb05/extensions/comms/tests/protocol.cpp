#include "../src/protocol.h"
#include <cassert>
#include <cstdio>
struct Symbol{unsigned duration0,level0,duration1,level1;};
int main(){
    Sample sample={0,false,false};
    assert(telemetry("MB05,seq=4294967295,run=1,rail=0",sample));
    assert(sample.seq==4294967295u && sample.run && !sample.rail);
    assert(telemetry("MB05,seq=0,run=0,rail=1",sample)&&sample.seq==0&&!sample.run&&sample.rail);
    const char* bad[]={"", "MB05,seq=,run=1,rail=0","MB05,seq=-1,run=0,rail=1","MB05,seq=4294967296,run=1,rail=0",
        "MB05,seq=1,run=2,rail=0","MB05,seq=1,run=1,rail=?","MB05,seq=1,run=1,rail=0;ARM","ARM"};
    for(auto line:bad)assert(!telemetry(line,sample));
    Symbol items[34]={{9000,0,4500,1}};
    uint32_t word=0xba45ff00;
    for(unsigned bit=0;bit<32;bit++)items[bit+1]={560,0,(word&(1u<<bit))?1690u:560u,1};
    items[33]={560,0,0,1};
    uint8_t addr=0,cmd=0;
    assert(nec(items,34,addr,cmd)&&addr==0&&cmd==0x45);
    for(unsigned bit=0;bit<32;bit++){
        auto &space=items[bit+1].duration1;
        unsigned previous=space;space=previous==560?1690:560;
        assert(!nec(items,34,addr,cmd));space=previous;
    }
    assert(!nec(items,33,addr,cmd));
    items[10].duration1=1000;
    assert(!nec(items,34,addr,cmd));items[10].duration1=1690;
    items[0].duration1=2250;
    assert(!nec(items,34,addr,cmd));
    puts("PASS: UART valid values, overflow, malformed or control text; full classic NEC, every single-bit corruption, truncation, ambiguous pulse and repeat.");
}
