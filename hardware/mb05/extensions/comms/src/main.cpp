#include <Arduino.h>
#include <WiFi.h>
#include <WebServer.h>
#include <BLEDevice.h>
#include <BLEUtils.h>
#include <BLEServer.h>
#include <driver/rmt.h>
#include <esp_system.h>
#include <esp_timer.h>
#include "protocol.h"

constexpr int log_rx=4, led_pin=5, unused_tx=7;
constexpr rmt_channel_t ir_channel=RMT_CHANNEL_2;
constexpr char service_uuid[]="76f19201-4d42-4055-8010-a0c000000001";
constexpr char char_uuid[]="76f19201-4d42-4055-8010-a0c000000002";
constexpr int64_t telemetry_timeout_us=1000000;
HardwareSerial mb(1);
WebServer web(80);
BLECharacteristic *status_item;
RingbufHandle_t ir_buffer=nullptr;
Sample sample={0,false,false};
bool received=false,led=false,discard=false;
int64_t last_seen_us=0;
uint32_t next_ble=0,ir_count=0;
char line_buffer[64];
size_t used=0;

bool fresh(){return received && esp_timer_get_time()-last_seen_us<telemetry_timeout_us;}
String status_json(){
    char output[180];
    if(fresh()) snprintf(output,sizeof output,"{\"source\":\"MB05\",\"seq\":%lu,\"run\":%d,\"rail\":%d,\"led\":%d,\"ir_frames\":%lu}",(unsigned long)sample.seq,sample.run,sample.rail,led,(unsigned long)ir_count);
    else snprintf(output,sizeof output,"{\"source\":\"NO_FRESH_DATA\",\"seq\":null,\"run\":null,\"rail\":null,\"led\":%d,\"ir_frames\":%lu}",led,(unsigned long)ir_count);
    return String(output);
}
class ReadStatus:public BLEServerCallbacks{
    void onDisconnect(BLEServer*) override{BLEDevice::startAdvertising();}
};
void setup(){
    pinMode(led_pin,OUTPUT);digitalWrite(led_pin,LOW);
    Serial.begin(115200);
    mb.begin(115200,SERIAL_8N1,log_rx,unused_tx);
    rmt_config_t cfg=RMT_DEFAULT_CONFIG_RX(GPIO_NUM_3,ir_channel);
    cfg.clk_div=80;cfg.rx_config.idle_threshold=12000;
    cfg.rx_config.filter_en=true;cfg.rx_config.filter_ticks_thresh=80;
    ESP_ERROR_CHECK(rmt_config(&cfg));
    ESP_ERROR_CHECK(rmt_driver_install(ir_channel,2048,0));
    ESP_ERROR_CHECK(rmt_get_ringbuf_handle(ir_channel,&ir_buffer));
    ESP_ERROR_CHECK(rmt_rx_start(ir_channel,true));
    WiFi.mode(WIFI_AP);
    char password[17];snprintf(password,sizeof password,"%08lx%08lx",(unsigned long)esp_random(),(unsigned long)esp_random());
    if(!WiFi.softAP("Butterfly-Bench",password)) {Serial.println("AP startup failed");}
    else Serial.printf("Local AP Butterfly-Bench, password %s, http://%s/\n",password,WiFi.softAPIP().toString().c_str());
    web.on("/",HTTP_GET,[]{web.send(200,"text/html; charset=utf-8","<meta charset=utf-8><meta http-equiv=refresh content=2><h2>MB0.5 台架只读状态</h2><p>run 是控制许可，rail 是动力轨电压达标，不代表正在飞行。</p><pre>"+status_json()+"</pre>");});
    web.on("/status",HTTP_GET,[]{web.send(200,"application/json",status_json());});
    web.begin();
    BLEDevice::init("Butterfly-Bench");
    BLEServer *server=BLEDevice::createServer();
    server->setCallbacks(new ReadStatus);
    BLEService *svc=server->createService(service_uuid);
    status_item=svc->createCharacteristic(char_uuid,BLECharacteristic::PROPERTY_READ);
    status_item->setValue("NO DATA");
    svc->start();
    BLEDevice::getAdvertising()->addServiceUUID(service_uuid);
    BLEDevice::getAdvertising()->setScanResponse(true);
    BLEDevice::startAdvertising();
}
void loop(){
    while(mb.available()){
        char value=mb.read();
        if(value=='\n'){
            line_buffer[used]=0;
            if(!discard && telemetry(line_buffer,sample)){received=true;last_seen_us=esp_timer_get_time();}
            used=0;discard=false;
        } else if(value=='\r' || value<' ' || value>'~'||used>=sizeof(line_buffer)-1) discard=true;
        else line_buffer[used++]=value;
    }
    size_t size=0;
    while(auto items=static_cast<rmt_item32_t*>(xRingbufferReceive(ir_buffer,&size,0))){
        uint8_t address,command;
        if(nec(items,size/sizeof(*items),address,command)){
            ++ir_count;
            Serial.printf("NEC address=%02x command=%02x\n",address,command);
            if(address==0x00 && (command==0x45 || command==0x46)){
                led=command==0x45;digitalWrite(led_pin,led);
            }
        }
        vRingbufferReturnItem(ir_buffer,items);
    }
    if(static_cast<int32_t>(millis()-next_ble)>=0){
        char text[21];
        if(fresh()) snprintf(text,sizeof text,"s%lu r%u p%u l%u",(unsigned long)sample.seq,sample.run,sample.rail,led);
        else snprintf(text,sizeof text,"NO DATA l%u",led);
        status_item->setValue(text);next_ble=millis()+200;
    }
    web.handleClient();delay(1);
}
