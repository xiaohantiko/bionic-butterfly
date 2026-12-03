# V3-MB-0.2 主板逐元件连接表

署名：赵栩晗。仅审核草案，不能下单生产。

由 `design.json` 生成；NC 是明确不接。封装栏仅候选，未绑定 PCB。电源和执行器待核条件见 README。

## 01 POWER

### U3 · TPS62163DSGR

候选封装：WSON-8 DSG 2x2 mm; EP numbering to verify

Fixed 5 V variant: FB tied to GND. VOS senses after inductor.

| 物理脚 | 引脚名 | 网络 |
|---|---|---|
| 1 | PGND | GND |
| 2 | VIN | BAT_RAW |
| 3 | EN | BAT_RAW |
| 4 | AGND | GND |
| 5 | FB | GND |
| 6 | VOS | 5V |
| 7 | SW | BUCK_SW |
| 8 | PG | 5V_PG |
| EP | PAD | GND |

### U4 · LT1962EMS8-3.3#PBF

候选封装：MSOP-8 MS8; replace old five-pin footprint

Reverse-output protected per ADI. SENSE Kelvin to C4 positive. Unused BYP MUST float; optional bypass would connect to OUT, not GND. 100 mA total design budget, not 300 mA board rating. E grade guaranteed 0..125 C.

| 物理脚 | 引脚名 | 网络 |
|---|---|---|
| 1 | OUT | 3V3 |
| 2 | SENSE | 3V3 |
| 3 | BYP | NC |
| 4 | GND | GND |
| 5 | /SHDN | 5V |
| 6 | NC | NC |
| 7 | NC | NC |
| 8 | IN | 5V |

### J1 · 2S battery + mid sense

候选封装：Direct solder pads; geometry TBD

Pin order is our board definition, not an existing battery connector pinout.

| 物理脚 | 引脚名 | 网络 |
|---|---|---|
| 1 | 1 | BAT_RAW |
| 2 | 2 | BAT_MID |
| 3 | 3 | GND |

### C1 · 10uF 25V X7R TDK C3216X7R1E106K160AB

候选封装：1206

Exact candidate; effective capacitance at 8.4 V, temperature, tolerance and aging NOT yet closed.

| 物理脚 | 引脚名 | 网络 |
|---|---|---|
| 1 | 1 | BAT_RAW |
| 2 | 2 | GND |

### C2 · 22uF 25V X5R TDK C3216X5R1E226M160AB

候选封装：1206

Exact candidate; effective C at 5.20 V and TPS62163 stability/transients NOT yet closed.

| 物理脚 | 引脚名 | 网络 |
|---|---|---|
| 1 | 1 | 5V |
| 2 | 2 | GND |

### L1 · 2.2uH Coilcraft XGL4020-222MEC

候选封装：Coilcraft XGL4020 land pattern; 4x4mm body

DCR max 21.5mOhm; 25 C saturation 2.7/4.4/6.2 A for 10/20/30% L reduction. Dynamic current-limit overshoot and hot operation require validation.

| 物理脚 | 引脚名 | 网络 |
|---|---|---|
| 1 | 1 | BUCK_SW |
| 2 | 2 | 5V |

### R1 · 10k 1%

候选封装：0402

PG is advisory only; it can float high in some unpowered/fault states. Not sole actuator permit.

| 物理脚 | 引脚名 | 网络 |
|---|---|---|
| 1 | 1 | 3V3 |
| 2 | 2 | 5V_PG |

### C3 · 10uF 25V X7R TDK C3216X7R1E106K160AB

候选封装：1206

At U4 IN; effective C >=1uF at 5.20 V required, pending DC-bias qualification.

| 物理脚 | 引脚名 | 网络 |
|---|---|---|
| 1 | 1 | 5V |
| 2 | 2 | GND |

### C4 · 10uF 25V X7R TDK C3216X7R1E106K160AB

候选封装：1206

At U4 OUT/SENSE; effective C >=3.3uF, ESR <=3 ohm, no BYP. DC-bias qualification pending.

| 物理脚 | 引脚名 | 网络 |
|---|---|---|
| 1 | 1 | 3V3 |
| 2 | 2 | GND |

### R25 · 3.0k 1%

候选封装：0603

Minimum-load provision. Included in total 100mA 3V3 output budget; not extra load outside that budget.

| 物理脚 | 引脚名 | 网络 |
|---|---|---|
| 1 | 1 | 3V3 |
| 2 | 2 | GND |

### TP1 · BAT_RAW test

候选封装：Direct solder pads; geometry TBD



| 物理脚 | 引脚名 | 网络 |
|---|---|---|
| 1 | 1 | BAT_RAW |

### TP2 · 5V test

候选封装：Direct solder pads; geometry TBD



| 物理脚 | 引脚名 | 网络 |
|---|---|---|
| 1 | 1 | 5V |

### TP3 · 3V3 test

候选封装：Direct solder pads; geometry TBD



| 物理脚 | 引脚名 | 网络 |
|---|---|---|
| 1 | 1 | 3V3 |

### TP4 · GND test

候选封装：Direct solder pads; geometry TBD



| 物理脚 | 引脚名 | 网络 |
|---|---|---|
| 1 | 1 | GND |

## 02 MCU AND DEBUG

### U1 · STM32F411CEU6

候选封装：UFQFPN-48 7x7mm + EP; EP mapping not yet bound

84MHz HSE/PLL design. Single VCAP1 requires 4.7uF. Pin numbering from ST DS10314.

| 物理脚 | 引脚名 | 网络 |
|---|---|---|
| 1 | VBAT | 3V3 |
| 2 | PC13 | NC |
| 3 | PC14-OSC32_IN | NC |
| 4 | PC15-OSC32_OUT | NC |
| 5 | PH0-OSC_IN | HSE_IN |
| 6 | PH1-OSC_OUT | HSE_OUT |
| 7 | NRST | NRST |
| 8 | VSSA/VREF− | GND |
| 9 | VDDA/VREF+ | VDDA |
| 10 | PA0 | VBAT_ADC |
| 11 | PA1 | VMID_ADC |
| 12 | PA2 | LOG_TX |
| 13 | PA3 | LOG_RX |
| 14 | PA4 | IMU_CS |
| 15 | PA5 | SPI_SCK |
| 16 | PA6 | SPI_MISO |
| 17 | PA7 | SPI_MOSI |
| 18 | PB0 | CURRENT_ADC |
| 19 | PB1 | NC |
| 20 | PB2 | BOOT1 |
| 21 | PB10 | NC |
| 22 | VCAP_1 | VCAP1 |
| 23 | VSS | GND |
| 24 | VDD | 3V3 |
| 25 | PB12 | ACT_PWR_EN |
| 26 | PB13 | ACT_SIG_EN |
| 27 | PB14 | 5V_PG |
| 28 | PB15 | NC |
| 29 | PA8 | IMU_INT |
| 30 | PA9 | CRSF_TX_MCU |
| 31 | PA10 | CRSF_RX_MCU |
| 32 | PA11 | NC |
| 33 | PA12 | NC |
| 34 | PA13 | SWDIO |
| 35 | VSS | GND |
| 36 | VDD | 3V3 |
| 37 | PA14 | SWCLK |
| 38 | PA15 | NC |
| 39 | PB3 | NC |
| 40 | PB4 | NC |
| 41 | PB5 | NC |
| 42 | PB6 | PWM_L_MCU |
| 43 | PB7 | PWM_R_MCU |
| 44 | BOOT0 | BOOT0 |
| 45 | PB8 | FB_SCL |
| 46 | PB9 | FB_SDA |
| 47 | VSS | GND |
| 48 | VDD | 3V3 |
| EP | exposed pad | GND |

### C5 · 100nF 10V X7R

候选封装：0402



| 物理脚 | 引脚名 | 网络 |
|---|---|---|
| 1 | 1 | 3V3 |
| 2 | 2 | GND |

### C6 · 100nF 10V X7R

候选封装：0402



| 物理脚 | 引脚名 | 网络 |
|---|---|---|
| 1 | 1 | 3V3 |
| 2 | 2 | GND |

### C7 · 100nF 10V X7R

候选封装：0402



| 物理脚 | 引脚名 | 网络 |
|---|---|---|
| 1 | 1 | 3V3 |
| 2 | 2 | GND |

### C8 · 4.7uF 10V X7R

候选封装：0603



| 物理脚 | 引脚名 | 网络 |
|---|---|---|
| 1 | 1 | 3V3 |
| 2 | 2 | GND |

### C9 · 4.7uF low ESR

候选封装：0603

UFQFPN48 single-VCAP package requirement. Do not feed any load from VCAP1.

| 物理脚 | 引脚名 | 网络 |
|---|---|---|
| 1 | 1 | VCAP1 |
| 2 | 2 | GND |

### R2 · 0R

候选封装：0402

Analog feed link; assess supply filtering and placement.

| 物理脚 | 引脚名 | 网络 |
|---|---|---|
| 1 | 1 | 3V3 |
| 2 | 2 | VDDA |

### C10 · 100nF 10V X7R

候选封装：0402



| 物理脚 | 引脚名 | 网络 |
|---|---|---|
| 1 | 1 | VDDA |
| 2 | 2 | GND |

### C11 · 1uF 10V X7R

候选封装：0603



| 物理脚 | 引脚名 | 网络 |
|---|---|---|
| 1 | 1 | VDDA |
| 2 | 2 | GND |

### C12 · 100nF 10V X7R

候选封装：0402

VBAT bypass, not battery input.

| 物理脚 | 引脚名 | 网络 |
|---|---|---|
| 1 | 1 | 3V3 |
| 2 | 2 | GND |

### R3 · 10k

候选封装：0402



| 物理脚 | 引脚名 | 网络 |
|---|---|---|
| 1 | 1 | 3V3 |
| 2 | 2 | NRST |

### C13 · 100nF 10V X7R

候选封装：0402



| 物理脚 | 引脚名 | 网络 |
|---|---|---|
| 1 | 1 | NRST |
| 2 | 2 | GND |

### R4 · 10k

候选封装：0402



| 物理脚 | 引脚名 | 网络 |
|---|---|---|
| 1 | 1 | BOOT0 |
| 2 | 2 | GND |

### R24 · 10k

候选封装：0402



| 物理脚 | 引脚名 | 网络 |
|---|---|---|
| 1 | 1 | BOOT1 |
| 2 | 2 | GND |

### JP1 · BOOT0 service pads

候选封装：Direct solder pads; geometry TBD

Open in normal operation; service access only.

| 物理脚 | 引脚名 | 网络 |
|---|---|---|
| 1 | 1 | BOOT0 |
| 2 | 2 | 3V3 |

### Y1 · ECS-80-12-30-JGN-TR 8MHz CL12pF

候选封装：ECS ECX-53 TWO pads; 5.0x3.2mm body

ESR <=100ohm, C0<=5pF, drive <=100uW. Two interchangeable terminals; NO grounded case pads. PCB startup/frequency/drive qualification pending.

| 物理脚 | 引脚名 | 网络 |
|---|---|---|
| 1 | XTAL | HSE_IN |
| 2 | XTAL | HSE_XTAL_OUT |

### R28 · 0R

候选封装：0603

Crystal drive-tuning provision. Start with 0R; not proof that drive power is safe. Recheck startup margin after changes.

| 物理脚 | 引脚名 | 网络 |
|---|---|---|
| 1 | 1 | HSE_OUT |
| 2 | 2 | HSE_XTAL_OUT |

### C14 · 18pF C0G Murata GRM1885C1H180JA01D

候选封装：0603

50V +/-5%; assumes 3pF equivalent stray. Initial tuning value, not measured final load.

| 物理脚 | 引脚名 | 网络 |
|---|---|---|
| 1 | 1 | HSE_IN |
| 2 | 2 | GND |

### C15 · 18pF C0G Murata GRM1885C1H180JA01D

候选封装：0603

Crystal side of R28. Match C14 and tune after PCB layout.

| 物理脚 | 引脚名 | 网络 |
|---|---|---|
| 1 | 1 | HSE_XTAL_OUT |
| 2 | 2 | GND |

### J2 · SWD + reset

候选封装：Direct solder pads; geometry TBD

3V3 is debugger target-voltage reference; do not inject a second supply.

| 物理脚 | 引脚名 | 网络 |
|---|---|---|
| 1 | 1 | 3V3 |
| 2 | 2 | GND |
| 3 | 3 | SWDIO |
| 4 | 4 | SWCLK |
| 5 | 5 | NRST |

### J3 · Independent log UART

候选封装：Direct solder pads; geometry TBD

3.3 V logic USB-UART only; power pin intentionally absent.

| 物理脚 | 引脚名 | 网络 |
|---|---|---|
| 1 | 1 | LOG_TX |
| 2 | 2 | LOG_RX |
| 3 | 3 | GND |

## 03 IMU CRSF AND SENSE

### U2 · LSM6DSOTR

候选封装：LGA-14L 2.5x3mm

Primary 4-wire SPI, clock mode3, 5.25MHz initial clock. Auxiliary pins per DS12140.

| 物理脚 | 引脚名 | 网络 |
|---|---|---|
| 1 | SDO/SA0 | SPI_MISO |
| 2 | SDx | GND |
| 3 | SCx | GND |
| 4 | INT1 | IMU_INT |
| 5 | VDDIO | 3V3 |
| 6 | GND | GND |
| 7 | GND | GND |
| 8 | VDD | 3V3 |
| 9 | INT2 | NC |
| 10 | OCS_Aux | NC |
| 11 | SDO_Aux | NC |
| 12 | CS | IMU_CS |
| 13 | SCL/SPC | SPI_SCK |
| 14 | SDA/SDI | SPI_MOSI |

### C16 · 100nF 10V X7R

候选封装：0402

At U2 VDDIO.

| 物理脚 | 引脚名 | 网络 |
|---|---|---|
| 1 | 1 | 3V3 |
| 2 | 2 | GND |

### C17 · 100nF 10V X7R

候选封装：0402

At U2 VDD.

| 物理脚 | 引脚名 | 网络 |
|---|---|---|
| 1 | 1 | 3V3 |
| 2 | 2 | GND |

### R5 · 10k

候选封装：0402



| 物理脚 | 引脚名 | 网络 |
|---|---|---|
| 1 | 1 | IMU_CS |
| 2 | 2 | 3V3 |

### J4 · ELRS receiver - board view

候选封装：Direct solder pads; geometry TBD

Board RX connects receiver TX; board TX connects receiver RX. 5 V is supply, UART is 3.3 V logic pending exact receiver revision check.

| 物理脚 | 引脚名 | 网络 |
|---|---|---|
| 1 | 1 | 5V |
| 2 | 2 | GND |
| 3 | 3 | CRSF_RX |
| 4 | 4 | CRSF_TX |

### R6 · 100R

候选封装：0402



| 物理脚 | 引脚名 | 网络 |
|---|---|---|
| 1 | 1 | CRSF_TX_MCU |
| 2 | 2 | CRSF_TX |

### R7 · 100R

候选封装：0402



| 物理脚 | 引脚名 | 网络 |
|---|---|---|
| 1 | 1 | CRSF_RX |
| 2 | 2 | CRSF_RX_MCU |

### C18 · 4.7uF 10V X7R

候选封装：0603

At receiver supply pads; validate WiFi/startup transients.

| 物理脚 | 引脚名 | 网络 |
|---|---|---|
| 1 | 1 | 5V |
| 2 | 2 | GND |

### R8 · 100k 0.1%

候选封装：0402



| 物理脚 | 引脚名 | 网络 |
|---|---|---|
| 1 | 1 | BAT_RAW |
| 2 | 2 | VBAT_ADC |

### R9 · 33k 0.1%

候选封装：0402



| 物理脚 | 引脚名 | 网络 |
|---|---|---|
| 1 | 1 | VBAT_ADC |
| 2 | 2 | GND |

### C19 · 10nF 10V X7R

候选封装：0402



| 物理脚 | 引脚名 | 网络 |
|---|---|---|
| 1 | 1 | VBAT_ADC |
| 2 | 2 | GND |

### R10 · 68k 0.1%

候选封装：0402



| 物理脚 | 引脚名 | 网络 |
|---|---|---|
| 1 | 1 | BAT_MID |
| 2 | 2 | VMID_ADC |

### R11 · 33k 0.1%

候选封装：0402



| 物理脚 | 引脚名 | 网络 |
|---|---|---|
| 1 | 1 | VMID_ADC |
| 2 | 2 | GND |

### C20 · 10nF 10V X7R

候选封装：0402



| 物理脚 | 引脚名 | 网络 |
|---|---|---|
| 1 | 1 | VMID_ADC |
| 2 | 2 | GND |

### J5 · Future feedback test pads

候选封装：Direct solder pads; geometry TBD

GPIO/I2C resource reservation only: no selected feedback sensor, no pullups, no completed motor-position loop.

| 物理脚 | 引脚名 | 网络 |
|---|---|---|
| 1 | 1 | FB_SCL |
| 2 | 2 | FB_SDA |
| 3 | 3 | GND |

## 04 POSITION SERVO INTERFACE

### U5 · TPS22810DRVR

候选封装：WSON-6 DRV 2x2 mm + EP

3 A silicon rating is not a validated board current rating; no active current limiting.

| 物理脚 | 引脚名 | 网络 |
|---|---|---|
| 1 | VOUT | ACT_SW |
| 2 | QOD | ACT_QOD |
| 3 | CT | ACT_CT |
| 4 | GND | GND |
| 5 | EN/UVLO | ACT_PWR_EN |
| 6 | VIN | ACT_IN |
| 7 | EP | GND |

### U6 · INA180A2IDBVR

候选封装：SOT-23-5 DBV pinout A

Gain 50. Measurement only; reverse/regenerative current not quantified by this unidirectional circuit.

| 物理脚 | 引脚名 | 网络 |
|---|---|---|
| 1 | OUT | CURRENT_OUT |
| 2 | GND | GND |
| 3 | IN+ | ACT_SW |
| 4 | IN- | ACT_V |
| 5 | VS | 3V3 |

### U7 · TXU0102DCUR

候选封装：VSSOP-8 DCU; NOT DCT

Both channels A to B. Active-high OE with R17 pulldown. Ioff/rail disconnect per TI, not a proof of full-system power sequencing or servo power-off isolation.

| 物理脚 | 引脚名 | 网络 |
|---|---|---|
| 1 | B2Y | PWM_R_BUF |
| 2 | GND | GND |
| 3 | VCCA | 3V3 |
| 4 | A2 | PWM_R_MCU |
| 5 | A1 | PWM_L_MCU |
| 6 | OE | ACT_SIG_EN |
| 7 | VCCB | VIO_PWM |
| 8 | B1Y | PWM_L_BUF |

### U10 · LT3008ITS8#TRMPBF

候选封装：TSOT-23-8 TS8; NOT DFN pin mapping

Nominal 4.5 V PWM signal supply ONLY, from 2S BAT_RAW. 20mA silicon capacity is not servo power. Reverse-input/output protection applies to this IC, not whole board.

| 物理脚 | 引脚名 | 网络 |
|---|---|---|
| 1 | /SHDN | BAT_RAW |
| 2 | GND | GND |
| 3 | GND | GND |
| 4 | GND | GND |
| 5 | IN | BAT_RAW |
| 6 | OUT | VIO_PWM |
| 7 | ADJ | VIO_ADJ |
| 8 | NC | NC |

### R26 · 130k 0.1%

候选封装：0603

Upper resistor; reference/tolerance/bias bounds in correction report.

| 物理脚 | 引脚名 | 网络 |
|---|---|---|
| 1 | 1 | VIO_PWM |
| 2 | 2 | VIO_ADJ |

### R27 · 20k 0.1%

候选封装：0603

Lower resistor; nominal divider current 30uA; below 619k maximum allowed by LT3008.

| 物理脚 | 引脚名 | 网络 |
|---|---|---|
| 1 | 1 | VIO_ADJ |
| 2 | 2 | GND |

### C29 · 10uF 25V X7R TDK C3216X7R1E106K160AB

候选封装：1206

At U10 IN; effective C at 8.4 V pending.

| 物理脚 | 引脚名 | 网络 |
|---|---|---|
| 1 | 1 | BAT_RAW |
| 2 | 2 | GND |

### C30 · 10uF 25V X7R TDK C3216X7R1E106K160AB

候选封装：1206

At U10 OUT; effective >=2.2uF and ESR<=3ohm per datasheet required; DC bias pending.

| 物理脚 | 引脚名 | 网络 |
|---|---|---|
| 1 | 1 | VIO_PWM |
| 2 | 2 | GND |

### TP5 · PWM signal rail test

候选封装：Direct solder pads; geometry TBD

Power measurement only; not actuator supply.

| 物理脚 | 引脚名 | 网络 |
|---|---|---|
| 1 | 1 | VIO_PWM |

### J6 · Matched actuator power input

候选封装：Direct solder pads; geometry TBD

Only a verified voltage source for the selected actuator. No connection to BAT_RAW in this revision.

| 物理脚 | 引脚名 | 网络 |
|---|---|---|
| 1 | 1 | ACT_IN |
| 2 | 2 | GND |

### J7 · Left position servo

候选封装：Direct solder pads; geometry TBD

Not a bare motor connection; connector pin order must be adapted to real servo.

| 物理脚 | 引脚名 | 网络 |
|---|---|---|
| 1 | 1 | GND |
| 2 | 2 | ACT_V |
| 3 | 3 | PWM_L |

### J8 · Right position servo

候选封装：Direct solder pads; geometry TBD

Not a bare motor connection.

| 物理脚 | 引脚名 | 网络 |
|---|---|---|
| 1 | 1 | GND |
| 2 | 2 | ACT_V |
| 3 | 3 | PWM_R |

### R12 · 47k

候选封装：0402



| 物理脚 | 引脚名 | 网络 |
|---|---|---|
| 1 | 1 | ACT_PWR_EN |
| 2 | 2 | GND |

### C21 · 10nF 25V X7R

候选封装：0402

Slew rate starting point for bench validation.

| 物理脚 | 引脚名 | 网络 |
|---|---|---|
| 1 | 1 | ACT_CT |
| 2 | 2 | GND |

### C22 · 10uF 16V X7R

候选封装：0805



| 物理脚 | 引脚名 | 网络 |
|---|---|---|
| 1 | 1 | ACT_IN |
| 2 | 2 | GND |

### C23 · 22uF 16V X5R

候选封装：0805

Capacitance is provisional, not a validated anti-brownout design.

| 物理脚 | 引脚名 | 网络 |
|---|---|---|
| 1 | 1 | ACT_V |
| 2 | 2 | GND |

### R13 · 100R pulse-rated TBD

候选封装：0603

Check discharge current and pulse energy against total load capacitance.

| 物理脚 | 引脚名 | 网络 |
|---|---|---|
| 1 | 1 | ACT_SW |
| 2 | 2 | ACT_QOD |

### R14 · 10mOhm 1% >=0.25W

候选封装：0805

Kelvin connections. 3 A gives 90mW nominal shunt dissipation; qualify pulse and thermal limits.

| 物理脚 | 引脚名 | 网络 |
|---|---|---|
| 1 | 1 | ACT_SW |
| 2 | 2 | ACT_V |

### C24 · 100nF 10V X7R

候选封装：0402

At INA180.

| 物理脚 | 引脚名 | 网络 |
|---|---|---|
| 1 | 1 | 3V3 |
| 2 | 2 | GND |

### R15 · 1k

候选封装：0402



| 物理脚 | 引脚名 | 网络 |
|---|---|---|
| 1 | 1 | CURRENT_OUT |
| 2 | 2 | CURRENT_ADC |

### C25 · 10nF 10V X7R

候选封装：0402



| 物理脚 | 引脚名 | 网络 |
|---|---|---|
| 1 | 1 | CURRENT_ADC |
| 2 | 2 | GND |

### R17 · 47k

候选封装：0402



| 物理脚 | 引脚名 | 网络 |
|---|---|---|
| 1 | 1 | ACT_SIG_EN |
| 2 | 2 | GND |

### R18 · 470R 1%

候选封装：0603

Limits signal short-to-GND current for stated rail range; not external overvoltage protection. Check edge and input current with actual servo.

| 物理脚 | 引脚名 | 网络 |
|---|---|---|
| 1 | 1 | PWM_L_BUF |
| 2 | 2 | PWM_L |

### R19 · 470R 1%

候选封装：0603

Same requirements as R18.

| 物理脚 | 引脚名 | 网络 |
|---|---|---|
| 1 | 1 | PWM_R_BUF |
| 2 | 2 | PWM_R |

### R20 · 100k

候选封装：0402



| 物理脚 | 引脚名 | 网络 |
|---|---|---|
| 1 | 1 | PWM_L |
| 2 | 2 | GND |

### R21 · 100k

候选封装：0402



| 物理脚 | 引脚名 | 网络 |
|---|---|---|
| 1 | 1 | PWM_R |
| 2 | 2 | GND |

### C26 · 100nF 10V X7R

候选封装：0402

At U7 VCCA.

| 物理脚 | 引脚名 | 网络 |
|---|---|---|
| 1 | 1 | 3V3 |
| 2 | 2 | GND |

### C27 · 100nF 10V X7R

候选封装：0402

At U7 VCCB.

| 物理脚 | 引脚名 | 网络 |
|---|---|---|
| 1 | 1 | VIO_PWM |
| 2 | 2 | GND |

### R22 · 100k

候选封装：0402



| 物理脚 | 引脚名 | 网络 |
|---|---|---|
| 1 | 1 | PWM_L_MCU |
| 2 | 2 | GND |

### R23 · 100k

候选封装：0402



| 物理脚 | 引脚名 | 网络 |
|---|---|---|
| 1 | 1 | PWM_R_MCU |
| 2 | 2 | GND |

