"""Run setup/loop and their real route callbacks with in-memory Arduino I/O."""
import argparse
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

BASE = Path(__file__).resolve().parents[1]
STUB = r'''
#pragma once
#include <cassert>
#include <cstdarg>
#include <cstdio>
#include <cstring>
#include <deque>
#include <functional>
#include <map>
#include <string>
#include <vector>
using String=std::string;
std::uint64_t clock_us=0;
uint32_t millis(){return static_cast<uint32_t>(clock_us/1000);}
int64_t esp_timer_get_time(){return static_cast<int64_t>(clock_us);}
constexpr int OUTPUT=1, LOW=0, SERIAL_8N1=1, WIFI_AP=1, HTTP_GET=1, GPIO_NUM_3=3;
int led_level=0;
void pinMode(int,int){} void digitalWrite(int,int state){led_level=state;} void delay(unsigned){}
unsigned esp_random(){return 123;}
struct HardwareSerial {
    explicit HardwareSerial(int){}
    std::deque<char> rx;
    void begin(int){} void begin(int,int,int,int){}
    int available(){return int(rx.size());}
    char read(){char c=rx.front();rx.pop_front();return c;}
    void println(const char*){} void printf(const char*,...){}
};
HardwareSerial Serial(0);
struct Wifi{void mode(int){} bool softAP(const char*, const char*){return true;}
    struct Ip{String toString(){return "127.0.0.1";}};Ip softAPIP(){return {};}
} WiFi;
struct WebServer {
    explicit WebServer(int){}
    std::map<String,std::function<void()>> get;
    String payload;
    void on(const char *name,int method,std::function<void()> h){assert(method==HTTP_GET);get[name]=h;}
    void send(int code,const char*,String text){assert(code==200);payload=text;}
    void handleClient(){} void begin(){}
};
struct BLECharacteristic{enum{PROPERTY_READ=1};String data;void setValue(const char* v){data=v;}};
struct BLEService{BLECharacteristic field;
    BLECharacteristic *createCharacteristic(const char*,int access){assert(access==BLECharacteristic::PROPERTY_READ);return &field;} void start(){}
};
struct BLEServerCallbacks;
struct BLEServer{BLEService svc;void setCallbacks(BLEServerCallbacks*){} BLEService* createService(const char*){return &svc;}};
struct BLEServerCallbacks{virtual void onDisconnect(BLEServer*){}};
struct Advertising{void addServiceUUID(const char*){} void setScanResponse(bool){}};
struct BLEDevice{
    static void init(const char*){} static BLEServer* createServer(){static BLEServer s;return &s;}
    static Advertising* getAdvertising(){static Advertising a;return &a;} static void startAdvertising(){}
};
using RingbufHandle_t=void*; using rmt_channel_t=int;
constexpr int RMT_CHANNEL_2=2;
struct rmt_item32_t{unsigned duration0,level0,duration1,level1;};
struct rmt_config_t{int clk_div;struct{int idle_threshold,filter_ticks_thresh;bool filter_en;}rx_config;};
#define RMT_DEFAULT_CONFIG_RX(a,b) {}
#define ESP_ERROR_CHECK(x) assert((x)==0)
int rmt_config(rmt_config_t*){return 0;} int rmt_driver_install(int,int,int){return 0;}
int rmt_get_ringbuf_handle(int,RingbufHandle_t*){return 0;} int rmt_rx_start(int,bool){return 0;}
std::vector<rmt_item32_t> ir;
void *xRingbufferReceive(RingbufHandle_t,size_t *sz,unsigned){*sz=ir.size()*sizeof(rmt_item32_t);return ir.empty()?nullptr:ir.data();}
void vRingbufferReturnItem(RingbufHandle_t,void*){ir.clear();}
'''
DRIVER = r'''
#include "main.cpp"
void inject(const String &s){mb.rx.insert(mb.rx.end(),s.begin(),s.end());}
void tick(uint64_t ms){clock_us=ms*1000;loop();}
void check(const char *state, const char *ble, bool lamp){
    web.get.at("/status")();assert(web.payload.find(state)!=String::npos);
    web.get.at("/")();assert(web.payload.find(state)!=String::npos);
    assert(status_item->data==ble && led_level==lamp);
}
void button(uint8_t address,uint8_t cmd){
    const uint32_t bits = address | uint32_t(uint8_t(~address))<<8 | uint32_t(cmd)<<16 | uint32_t(uint8_t(~cmd))<<24;
    ir.push_back({9000,0,4500,1});
    for(unsigned k=0;k<32;k++){ir.push_back({560,0,(bits&(1u<<k))?1690u:560u,1});}
    ir.push_back({560,0,0,1});
}
int main(){
    const char *stale="\"seq\":null,\"run\":null,\"rail\":null";
    const char *run="\"seq\":42,\"run\":1,\"rail\":1";
    setup();assert(web.get.size()==2);tick(0);check(stale,"NO DATA l0",false);
    inject("MB05,seq=42,ru");tick(100);check(stale,"NO DATA l0",false);
    inject("n=1,rail=1\n");tick(200);check(run,"s42 r1 p1 l0",false);
    button(0x00,0x45);tick(400);check(run,"s42 r1 p1 l1",true);
    inject(String(128,'x')+"MB05,seq=43,run=0,rail=1\n");tick(600);check(run,"s42 r1 p1 l1",true);
    button(0x11,0x46);tick(800);check(run,"s42 r1 p1 l1",true);
    inject("MB05,seq=43,run=0,rail=1\r\n");tick(1000);check(run,"s42 r1 p1 l1",true);
    tick(1199);check(run,"s42 r1 p1 l1",true);
    tick(1200);check(stale,"NO DATA l1",true);
    button(0,0x46);tick(1400);check(stale,"NO DATA l0",false);
    // A disconnected mainboard must stay stale after one full 32-bit millis cycle.
    const uint64_t wrap=uint64_t(1)<<32;
    tick(wrap+200);web.get.at("/status")();
    if(web.payload.find(stale)==String::npos) {puts("FAIL: stale sample reappeared after millis wrap");return 2;}
    // A fresh sample astride a later wrap remains valid until its true age reaches 1000 ms.
    inject("MB05,seq=0,run=0,rail=1\n");tick(2*wrap-100);
    tick(2*wrap+899);web.get.at("/status")();assert(web.payload.find("\"seq\":0,\"run\":0,\"rail\":1")!=String::npos);
    tick(2*wrap+900);web.get.at("/status")();assert(web.payload.find(stale)!=String::npos);
    puts("PASS: BLE/HTTP boot, partial and malformed UART, IR lamp, timeout, cold restart and millis wrap.");
}
'''

if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--compiler',default='c++')
    args=parser.parse_args()
    with TemporaryDirectory() as tmp:
        base=Path(tmp)
        (base/'host.h').write_text(STUB)
        for name in ('Arduino.h','WiFi.h','WebServer.h','BLEDevice.h','BLEUtils.h','BLEServer.h',
                     'driver/rmt.h','esp_system.h','esp_timer.h'):
            path=base/name
            path.parent.mkdir(exist_ok=True)
            path.write_text('#include "host.h"\n')
        (base/'run.cpp').write_text(DRIVER)
        subprocess.run([args.compiler,'-std=c++11','-Wall','-Werror','-I',str(base),'-I',str(BASE/'src'),
                        str(base/'run.cpp'),'-o',str(base/'run')],check=True)
        subprocess.run([str(base/'run')],check=True)
