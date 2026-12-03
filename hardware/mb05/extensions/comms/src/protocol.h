#pragma once
#include <stdint.h>
#include <stddef.h>
#include <string.h>
struct Sample {uint32_t seq; bool run,rail;};
inline bool telemetry(const char *line,Sample &out) {
    if(strncmp(line,"MB05,seq=",9)) return false;
    const char *pos=line+9;
    if(*pos<'0'||*pos>'9') return false;
    uint32_t value=0;
    while(*pos>='0'&&*pos<='9') {
        unsigned digit=static_cast<unsigned>(*pos++-'0');
        if(value>(UINT32_MAX-digit)/10) return false;
        value=value*10+digit;
    }
    if(strlen(pos)!=13 || strncmp(pos,",run=",5) || (pos[5]!='0'&&pos[5]!='1') ||
        strncmp(pos+6,",rail=",6) || (pos[12]!='0'&&pos[12]!='1')) return false;
    out={value,pos[5]=='1',pos[12]=='1'};
    return true;
}
inline bool within(unsigned n,unsigned low,unsigned high){return n>=low && n<=high;}
template<typename Item>
bool nec(const Item *items,size_t length,uint8_t &addr,uint8_t &cmd) {
    if(length<34 || length>35 || items[0].level0!=0 || !within(items[0].duration0,7500,10500) ||
       items[0].level1!=1 || !within(items[0].duration1,3600,5500)) return false;
    uint32_t bits=0;
    for(unsigned index=0;index<32;index++){
        const Item &item=items[index+1];
        if(item.level0!=0 || item.level1!=1 || !within(item.duration0,340,800)) return false;
        if(within(item.duration1,1200,2100)) bits|=uint32_t(1)<<index;
        else if(!within(item.duration1,340,800)) return false;
    }
    if(items[33].level0!=0||!within(items[33].duration0,340,800)) return false;
    uint8_t address=bits, inverse_address=bits>>8, command=bits>>16, inverse_command=bits>>24;
    if((address^inverse_address)!=255 || (command^inverse_command)!=255) return false;
    addr=address;cmd=command;return true;
}
