#define LOG_UART 0x40004400u
static struct {
    char bytes[48];
    unsigned sent, length, sequence;
    uint32_t previous;
} log_tx;
static void append_text(const char *src) {
    while (*src) log_tx.bytes[log_tx.length++]=*src++;
}
static void append_uint(unsigned value) {
    char reverse[10];
    unsigned count=0;
    do { reverse[count++]=(char)('0'+value%10u);value/=10u; } while(value);
    while(count) log_tx.bytes[log_tx.length++]=reverse[--count];
}
static void log_setup(void) {
    REG(0x40023840u)|=BIT(17);
    (void)REG(0x40023840u);
    alt(PORTA,2,7);
    REG(LOG_UART+8)=139;
    REG(LOG_UART+12)=BIT(13)|BIT(3);
}
static void log_sample(uint32_t now,int running,int rail) {
    if(log_tx.sent==log_tx.length && now-log_tx.previous>=100u) {
        log_tx.sent=0;log_tx.length=0;log_tx.previous=now;
        append_text("MB05,seq=");append_uint(log_tx.sequence++);
        append_text(",run=");append_uint(running!=0);
        append_text(",rail=");append_uint(rail!=0);append_text("\n");
    }
}
static void log_transmit_byte(void) {
    if(log_tx.sent<log_tx.length && (REG(LOG_UART)&BIT(7)))
        REG(LOG_UART+4)=(uint8_t)log_tx.bytes[log_tx.sent++];
}
