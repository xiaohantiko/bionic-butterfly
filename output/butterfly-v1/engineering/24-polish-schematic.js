/* LCEDA Pro V3.2.186: minimal schematic presentation cleanup.
 * Official APIs: sch_PrimitiveAttribute.{getAll,modify}, sch_PrimitiveWire.{get,modify},
 * sch_PrimitiveComponent.{get,delete}, sch_ManufactureData.getNetlistFile.
 * All NET strings preserved. Component, pin and interface positions preserved.
 * 3-page preflight before edits; ENET compared after first port deletion and again at end.
 * API schematic Y increases upward (native source Y uses the opposite sign).
 */
(async()=>{
const DATA=[{"uuid":"5e143def43d87f4d","name":"01_MCU_RF","parts":[{"ref":"U1","id":"86d12c3d8e78d4d5","value":null},{"ref":"C1","id":"a897f69ca5449cc1","value":"100nF"},{"ref":"C2","id":"288097155b24965a","value":"DNP"},{"ref":"C3","id":"e65b841ed40518be","value":"100pF"},{"ref":"C4","id":"9a85d4ae7481dc75","value":"1uF"},{"ref":"C5","id":"b4cb1427cb19345d","value":"100nF"},{"ref":"C6","id":"56ab99e04b49be60","value":"100nF"},{"ref":"C7","id":"f4b12fe24906e066","value":"4.7uF"},{"ref":"Y1","id":"ca512634570d9415","value":"32MHz CL8pF UNQUALIFIED"},{"ref":"C8","id":"a7d67ed2e466ef1c","value":"12pF"},{"ref":"C9","id":"9e467f86c82efcb3","value":"12pF"},{"ref":"C10","id":"351f413f07ed7a41","value":"0.8pF"},{"ref":"L1","id":"e79ed9cca5990262","value":"3.9nH"},{"ref":"R2","id":"7f0294403833cee0","value":"10kΩ"}],"wires":[{"ref":"U1","pin":"49","net":"GND","wire":"342e229da30da284","port":"8d79333df78f61d7"},{"ref":"U1","pin":"48","net":"3V3","wire":"e4d2be2e28874710","port":"81bfbdf10caa8fcf"},{"ref":"U1","pin":"46","net":"DEC4","wire":"2f19fb0fb79c71ad","port":"2874c7c083e63aa9"},{"ref":"U1","pin":"45","net":"GND","wire":"bde5b95e42e72088","port":"d93c0ddb3c80229b"},{"ref":"U1","pin":"36","net":"3V3","wire":"4d847bacf24a4102","port":"7fd610c37862e155"},{"ref":"U1","pin":"35","net":"HFXO_2","wire":"d750658ed74c0c6b","port":"f6eb085e45df3fb0"},{"ref":"U1","pin":"34","net":"HFXO_1","wire":"b3d88a904465bf7f","port":"18a72d241419e01d"},{"ref":"U1","pin":"33","net":"DEC3","wire":"c660f0a08bc23e09","port":"95a2aaca1f18d905"},{"ref":"U1","pin":"32","net":"DEC2_DNP","wire":"02d9cc141ed853be","port":"ebb8395cd854a7fc"},{"ref":"U1","pin":"31","net":"GND","wire":"4859c0694f5aae1d","port":"478d138f2c3ed496"},{"ref":"U1","pin":"30","net":"RF_SOC","wire":"fa28e8ff4448424c","port":"85b640964187ba61"},{"ref":"U1","pin":"26","net":"SWDIO","wire":"aecba6ae17155667","port":"9fe7fe111578f107"},{"ref":"U1","pin":"25","net":"SWDCLK","wire":"8e910aa76f80233a","port":"598519f9d237c638"},{"ref":"U1","pin":"24","net":"nRESET","wire":"99321ae2968e6416","port":"7b9ac9eb4ab698fd"},{"ref":"U1","pin":"23","net":"UART_RX","wire":"27355a9669062706","port":"5a51e2e7b17896e5"},{"ref":"U1","pin":"22","net":"UART_TX","wire":"792beca3bdd4008f","port":"5d6a32a7cb1fc7c3"},{"ref":"U1","pin":"21","net":"SPI_MISO","wire":"0ef963dee055c46f","port":"5348b05d6ac09ece"},{"ref":"U1","pin":"20","net":"SPI_MOSI","wire":"fa6c6d06a337fd0f","port":"182d38fe03edf73a"},{"ref":"U1","pin":"19","net":"SPI_SCK","wire":"b5adf970952f7357","port":"560b483850c63ef4"},{"ref":"U1","pin":"18","net":"IMU_CS","wire":"a71c1a09bf385ea4","port":"fb4631b4316435c4"},{"ref":"U1","pin":"17","net":"IMU_INT","wire":"f609eaf7dbc4044f","port":"e6a265541c843f6b"},{"ref":"U1","pin":"16","net":"SERVO_EN_MCU","wire":"4e3b101a11ffc9ad","port":"25f02635fd8694e6"},{"ref":"U1","pin":"15","net":"PWM_R_MCU","wire":"2dbe96dc010df1e9","port":"9b543c247102d781"},{"ref":"U1","pin":"14","net":"PWM_L_MCU","wire":"35e552e83806b77a","port":"c8aef1e07f129fb7"},{"ref":"U1","pin":"13","net":"3V3","wire":"3303cc8d38b34354","port":"d612a8535e0b5010"},{"ref":"U1","pin":"6","net":"ISERVO_SENSE","wire":"98b6fbabbc062a7e","port":"95c0059892e64e12"},{"ref":"U1","pin":"5","net":"VMID_SENSE","wire":"b99654905b6bf7da","port":"7c4b3323ba64643d"},{"ref":"U1","pin":"4","net":"VBAT_SENSE","wire":"4cd231b7d9a4d0dc","port":"fb41aa79dfbdfc17"},{"ref":"U1","pin":"1","net":"DEC1","wire":"125c94d18dc18aa7","port":"a69a81e4cd87af85"},{"ref":"C1","pin":"2","net":"GND","wire":"52652703b47229c2","port":"e3c53b1e2eebf90f"},{"ref":"C1","pin":"1","net":"DEC1","wire":"b3fd31631106bbff","port":"4469b572dc0b903a"},{"ref":"C2","pin":"1","net":"DEC2_DNP","wire":"565f9396d5a1121f","port":"fcfb8b822ea62c60"},{"ref":"C2","pin":"2","net":"GND","wire":"7006531b2b74db43","port":"3652d11d0fa57c8c"},{"ref":"C3","pin":"1","net":"DEC3","wire":"8c9086732f64873f","port":"2a33b00dbe5c0c7b"},{"ref":"C3","pin":"2","net":"GND","wire":"99a5bb5d2d66b321","port":"9c25775a8103ee46"},{"ref":"C4","pin":"1","net":"DEC4","wire":"d9a3438377b387a3","port":"f6b9305df0ce40dc"},{"ref":"C4","pin":"2","net":"GND","wire":"4a312ef3a53ff8ee","port":"b0bbb7725570337a"},{"ref":"C5","pin":"2","net":"GND","wire":"39e4bb79d19fb642","port":"2f3622318cf1d32f"},{"ref":"C5","pin":"1","net":"3V3","wire":"1dbe459690f0b8ef","port":"6891d818b6d29abb"},{"ref":"C6","pin":"2","net":"GND","wire":"c4a778999e131469","port":"98fc50d5eee7cd81"},{"ref":"C6","pin":"1","net":"3V3","wire":"ef90a85318c6336b","port":"9bded46384911000"},{"ref":"C7","pin":"1","net":"3V3","wire":"66a10f295d3d022a","port":"794ea2b1dd634c81"},{"ref":"C7","pin":"2","net":"GND","wire":"88903654a22c6bf3","port":"00d9e58956967f08"},{"ref":"Y1","pin":"1","net":"HFXO_1","wire":"18b3d5642a362f7b","port":"4389c8617889cc75"},{"ref":"Y1","pin":"3","net":"HFXO_2","wire":"03b8b6919b020d5f","port":"523846fc750a72b9"},{"ref":"Y1","pin":"4","net":"GND","wire":"b58ed3100ccf978f","port":"ab6a93d3b2046680"},{"ref":"Y1","pin":"2","net":"GND","wire":"1df7237048c71058","port":"cf0812864c8561cf"},{"ref":"C8","pin":"1","net":"HFXO_1","wire":"56627757a65ea165","port":"3664d2514e016b57"},{"ref":"C8","pin":"2","net":"GND","wire":"0d80df8713567e03","port":"1454feeb46b6e0db"},{"ref":"C9","pin":"1","net":"HFXO_2","wire":"76c0eea82f7bda05","port":"1c09c95cf45084d1"},{"ref":"C9","pin":"2","net":"GND","wire":"72283b99f17b6ff9","port":"57ff507d8922c251"},{"ref":"C10","pin":"1","net":"RF_SOC","wire":"f7b8f667a503819d","port":"ce6c5c2ed6176206"},{"ref":"C10","pin":"2","net":"GND","wire":"003530ca990fbb58","port":"02981f5e0d981309"},{"ref":"L1","pin":"2","net":"RF_50OHM","wire":"1a2683e20bab5485","port":"13812a0bde914846"},{"ref":"L1","pin":"1","net":"RF_SOC","wire":"f1c9247043d1ad50","port":"9daa249565224129"},{"ref":"R2","pin":"2","net":"3V3","wire":"97f7ee741f7da3ec","port":"5a6c2bb61370277e"},{"ref":"R2","pin":"1","net":"nRESET","wire":"d9698781782a5a7c","port":"e7c909da8853d795"}],"interfaces":[{"wire":"86b2d94f87eecf1d","net":"RF_50OHM","x":480,"y":1190,"ex":335,"ey":1190},{"wire":"8a6554bea916c28d","net":"GND","x":480,"y":1210,"ex":335,"ey":1210}]},{"uuid":"76744b91f20856d7","name":"02_POWER_SERVO","parts":[{"ref":"U3","id":"43689f67063855f4","value":null},{"ref":"C11","id":"eb17dac8c3d6f8ad","value":"1uF"},{"ref":"C12","id":"15512bfa019296f9","value":"4.7uF X7R UNQUALIFIED"},{"ref":"JP1","id":"c20b6859c728559c","value":null},{"ref":"JP2","id":"4dc3c8f1e926aaa6","value":null},{"ref":"U4","id":"1c1c96a4aa6c9b25","value":null},{"ref":"C16","id":"2242bfdd52bd1431","value":"10uF X7R UNQUALIFIED"},{"ref":"C15","id":"cd9ffc55471b42e2","value":"10nF"},{"ref":"C17","id":"2ecf74558a3868c6","value":"22uF"},{"ref":"R3","id":"ce15398e75ea5e1f","value":"1kΩ"},{"ref":"R4","id":"6b20f7faaa040825","value":"100kΩ"},{"ref":"R5","id":"c5c66e6b7f22a9ac","value":"100Ω"},{"ref":"R6","id":"21b9986ae5fe9129","value":"10mΩ >=0.25W UNQUALIFIED"},{"ref":"U5","id":"eac2d458fb7d85e3","value":null},{"ref":"C18","id":"ec2d20377400a910","value":"100nF"},{"ref":"R7","id":"e9d63b31393b8e1d","value":"1kΩ"},{"ref":"C19","id":"352a7f67860069f3","value":"10nF"}],"wires":[{"ref":"U3","pin":"1","net":"BAT_RAW","wire":"de68b1efe2789dc6","port":"47c3d64a6fcb5e50"},{"ref":"U3","pin":"2","net":"GND","wire":"902f6c6154da4d52","port":"98c32ab76343973f"},{"ref":"U3","pin":"5","net":"3V3","wire":"134a80845ceb8b12","port":"fe5c32e04ba98493"},{"ref":"C11","pin":"1","net":"BAT_RAW","wire":"ef5446bcd0acfcc5","port":"16895a059f658c8b"},{"ref":"C11","pin":"2","net":"GND","wire":"b624eee900ca6b35","port":"20541640cc03e06d"},{"ref":"C12","pin":"1","net":"3V3","wire":"a22d1ce7afbbed65","port":"ae2592bda7177d8e"},{"ref":"C12","pin":"2","net":"GND","wire":"07f2bc84f9149e07","port":"96e7766884ca2cc6"},{"ref":"JP1","pin":"2","net":"SERVO_IN","wire":"41e3eff9e6411b0a","port":"82a29dec3b7a9fc4"},{"ref":"JP1","pin":"1","net":"BAT_RAW","wire":"3227e16b19933a7f","port":"4436454135196470"},{"ref":"JP2","pin":"2","net":"SERVO_IN","wire":"37bba3ca770cbece","port":"c0e742c3263f7968"},{"ref":"JP2","pin":"1","net":"SERVO_EXT","wire":"9d9c17ab9eb2210c","port":"1edd3a7016ea5ae9"},{"ref":"U4","pin":"1","net":"SERVO_SW","wire":"7f0ca2ef78430eaf","port":"4db46f1110d30eb6"},{"ref":"U4","pin":"2","net":"QOD","wire":"a1d1042110ad0e9c","port":"f4ef09b8598c59ae"},{"ref":"U4","pin":"3","net":"SW_CT","wire":"50d4fbf03247fabe","port":"645b64a5435267f9"},{"ref":"U4","pin":"4","net":"GND","wire":"7e6a545e157ee8ea","port":"c2c8d9b1658b6772"},{"ref":"U4","pin":"5","net":"SERVO_EN","wire":"a507a9e4f9a27dcf","port":"94668b61a5e59afe"},{"ref":"U4","pin":"6","net":"SERVO_IN","wire":"4caf63a410ec650a","port":"d87c2fb34bc14b11"},{"ref":"U4","pin":"7","net":"GND","wire":"7b5e680821a9610b","port":"5541a2634a2af6ab"},{"ref":"C16","pin":"2","net":"GND","wire":"b31a23fd4eafb1d3","port":"a47162e9fed7d30f"},{"ref":"C16","pin":"1","net":"SERVO_IN","wire":"c7aaded46e64919d","port":"eed2065f1b0d5013"},{"ref":"C15","pin":"1","net":"SW_CT","wire":"799df51bd666db37","port":"687f4d7fb79aebb6"},{"ref":"C15","pin":"2","net":"GND","wire":"cc5da93c2884a8c6","port":"5522540b7c2b4fc5"},{"ref":"C17","pin":"1","net":"SERVO_V","wire":"e4cb4954915168bd","port":"618ff6053d527b31"},{"ref":"C17","pin":"2","net":"GND","wire":"13c1a336f4f511d0","port":"d6a6ea8bb84526e0"},{"ref":"R3","pin":"2","net":"SERVO_EN","wire":"4f087dc9d49466f2","port":"2733ce3af2caf564"},{"ref":"R3","pin":"1","net":"SERVO_EN_MCU","wire":"27bba02a2ec35dbc","port":"54fe197e34166c46"},{"ref":"R4","pin":"2","net":"GND","wire":"a902bf7f5ae7eb03","port":"4776f0530ed8efd6"},{"ref":"R4","pin":"1","net":"SERVO_EN","wire":"4d6f489bc10ebcde","port":"0ffd0ea37fb9d420"},{"ref":"R5","pin":"2","net":"QOD","wire":"7542599dbb2fbdb7","port":"4fb04680cc202fe1"},{"ref":"R5","pin":"1","net":"SERVO_SW","wire":"7eff82ddc835c8ce","port":"299fe84543e5b85a"},{"ref":"R6","pin":"2","net":"SERVO_V","wire":"ed55789f9b51ef35","port":"c0175d5df249127a"},{"ref":"R6","pin":"1","net":"SERVO_SW","wire":"3f22f5fc54541a60","port":"b4bd7073204ffaa5"},{"ref":"U5","pin":"1","net":"CURRENT_OUT","wire":"ce16876e9cad9b8d","port":"faeefca6a1be12a8"},{"ref":"U5","pin":"2","net":"GND","wire":"a5ea7ee8bc04baa5","port":"ab1304ce700c1d4d"},{"ref":"U5","pin":"3","net":"SERVO_SW","wire":"622c75916c5a0a04","port":"4ecab4d601b492b1"},{"ref":"U5","pin":"4","net":"SERVO_V","wire":"379cb19ffbab4dd1","port":"5421349d7ca554c4"},{"ref":"U5","pin":"5","net":"3V3","wire":"37b75d0e71136208","port":"afa8caae130dd925"},{"ref":"C18","pin":"2","net":"GND","wire":"fb3fb623504bfc73","port":"0d60b0ca51fa59e3"},{"ref":"C18","pin":"1","net":"3V3","wire":"a85e4788d3bad155","port":"a5bd74a9a3940be4"},{"ref":"R7","pin":"2","net":"ISERVO_SENSE","wire":"537dad950937a2b6","port":"263716cfacca7cbd"},{"ref":"R7","pin":"1","net":"CURRENT_OUT","wire":"b7565be790a9a702","port":"79d8e21b19618bad"},{"ref":"C19","pin":"1","net":"ISERVO_SENSE","wire":"8702c914733dccc8","port":"e3cf221e85c5e210"},{"ref":"C19","pin":"2","net":"GND","wire":"30334289e54acbe4","port":"efabfde06bcf09a4"}],"interfaces":[{"wire":"377830f3d2de0d02","net":"BAT_RAW","x":160,"y":1180,"ex":15,"ey":1180},{"wire":"6bb4af0dc1d837b6","net":"BAT_MID","x":160,"y":1200,"ex":15,"ey":1200},{"wire":"69f42bd2d022e56c","net":"GND","x":160,"y":1220,"ex":15,"ey":1220},{"wire":"fc58bef35c29fdb3","net":"GND","x":480,"y":1180,"ex":335,"ey":1180},{"wire":"43fac79e41aeee3f","net":"SERVO_V","x":480,"y":1200,"ex":335,"ey":1200},{"wire":"007326cfeb8a79e3","net":"PWM_L","x":480,"y":1220,"ex":335,"ey":1220},{"wire":"4de7e57a373013aa","net":"GND","x":800,"y":1180,"ex":655,"ey":1180},{"wire":"5afd12c55a27b313","net":"SERVO_V","x":800,"y":1200,"ex":655,"ey":1200},{"wire":"a7b8ed18043c7e2d","net":"PWM_R","x":800,"y":1220,"ex":655,"ey":1220},{"wire":"f1529c25ec89ffac","net":"SERVO_EXT","x":1120,"y":1190,"ex":975,"ey":1190},{"wire":"9e3adfee7dda51b1","net":"GND","x":1120,"y":1210,"ex":975,"ey":1210}]},{"uuid":"442d13ae1600dedd","name":"03_IMU_IO_SENSE","parts":[{"ref":"U2","id":"42a5038691253260","value":null},{"ref":"C13","id":"a47b5518cd708802","value":"100nF"},{"ref":"C14","id":"c99ad2d555fff9c2","value":"100nF"},{"ref":"R1","id":"f8c06a4eef8b7c27","value":"47kΩ"},{"ref":"R8","id":"f8818dcf730cb649","value":"1MΩ"},{"ref":"R9","id":"62366a67769ec61e","value":"330kΩ"},{"ref":"C20","id":"f9b6a5d8c9f851df","value":"10nF"},{"ref":"R10","id":"7ffb4db9a882457f","value":"680kΩ"},{"ref":"R11","id":"8b4ca7ff7c75af42","value":"330kΩ"},{"ref":"C21","id":"4a4d73f5b4533869","value":"10nF"},{"ref":"R12","id":"028fce99a30be303","value":"1kΩ"},{"ref":"R14","id":"d29bc36fae8778f9","value":"100kΩ"},{"ref":"R13","id":"0ec9408ee945d548","value":"1kΩ"},{"ref":"R15","id":"9a26f914a315b622","value":"100kΩ"}],"wires":[{"ref":"U2","pin":"1","net":"SPI_MISO","wire":"4fd6377fddb0ac16","port":"d3832fb0c7619913"},{"ref":"U2","pin":"2","net":"GND","wire":"730498c48fa863e8","port":"62024259075753eb"},{"ref":"U2","pin":"3","net":"GND","wire":"f161f13e8ee0dabb","port":"873dffddf9ca74f8"},{"ref":"U2","pin":"4","net":"IMU_INT","wire":"c1575b735ddcaf1d","port":"ea09a2811616f209"},{"ref":"U2","pin":"5","net":"3V3","wire":"c4f026b3099ca472","port":"a5d0a5394d3e3639"},{"ref":"U2","pin":"6","net":"GND","wire":"0a9762c166f42da4","port":"81f028154bc38b40"},{"ref":"U2","pin":"7","net":"GND","wire":"015672c61a271cff","port":"91b6060bd27f8893"},{"ref":"U2","pin":"8","net":"3V3","wire":"2e3c5c617460a5df","port":"61318046f149be15"},{"ref":"U2","pin":"12","net":"IMU_CS","wire":"24e4c25540fa93b5","port":"545c8691b57ba7b5"},{"ref":"U2","pin":"13","net":"SPI_SCK","wire":"6b19b17c2d631591","port":"63afe992e0e80b72"},{"ref":"U2","pin":"14","net":"SPI_MOSI","wire":"bb123865347f4075","port":"5e6f5bec9dd75045"},{"ref":"C13","pin":"2","net":"GND","wire":"82f8c4ff5c3521ef","port":"1ff2c3791795b269"},{"ref":"C13","pin":"1","net":"3V3","wire":"a252b3100aa4a229","port":"bb60fb0cccc9cbc1"},{"ref":"C14","pin":"2","net":"GND","wire":"254ad7ce6941ebf9","port":"2c37cf477f152dba"},{"ref":"C14","pin":"1","net":"3V3","wire":"727f40d20ccb5557","port":"cb3b85d80102c1b4"},{"ref":"R1","pin":"2","net":"3V3","wire":"0d00d39544a1ec2b","port":"d1f5c7c605e0f633"},{"ref":"R1","pin":"1","net":"IMU_CS","wire":"bafcc684e9409914","port":"fab6409795227882"},{"ref":"R8","pin":"2","net":"VBAT_SENSE","wire":"da271d07d96aaa56","port":"712bf55796a88f2f"},{"ref":"R8","pin":"1","net":"BAT_RAW","wire":"81d17e6b9da3531b","port":"27087b45e82f3b98"},{"ref":"R9","pin":"2","net":"GND","wire":"4a502a2639386ea9","port":"e19ba1eb440e411a"},{"ref":"R9","pin":"1","net":"VBAT_SENSE","wire":"d04a5603e648e61d","port":"9dbb447b12382800"},{"ref":"C20","pin":"1","net":"VBAT_SENSE","wire":"67d168039f3e6283","port":"587c86f7f06741d2"},{"ref":"C20","pin":"2","net":"GND","wire":"5ff543bcf98d8b61","port":"4ecf7c6093ce2df6"},{"ref":"R10","pin":"2","net":"VMID_SENSE","wire":"048561cb29ef5fe2","port":"04f8e1c98993d40a"},{"ref":"R10","pin":"1","net":"BAT_MID","wire":"98f29ba7e8343ba4","port":"eca93d0bb3c9c3d9"},{"ref":"R11","pin":"2","net":"GND","wire":"7b0fc3d6105a7537","port":"86af4e310938f621"},{"ref":"R11","pin":"1","net":"VMID_SENSE","wire":"997c8fe2096ee154","port":"31d8e47f2a895061"},{"ref":"C21","pin":"1","net":"VMID_SENSE","wire":"4b5288607bbf3b84","port":"e515f7fcc174255a"},{"ref":"C21","pin":"2","net":"GND","wire":"678746227662d4bc","port":"635e2ee8425c921a"},{"ref":"R12","pin":"2","net":"PWM_L","wire":"1fa50a27bc723424","port":"e634f98551e57920"},{"ref":"R12","pin":"1","net":"PWM_L_MCU","wire":"b897fab0663a9b40","port":"f0cdad66dffe4997"},{"ref":"R14","pin":"2","net":"GND","wire":"db44c9b6b243c152","port":"95e7c1db5e469ee2"},{"ref":"R14","pin":"1","net":"PWM_L","wire":"e45ce7656c7989b7","port":"5dc4a1d4a2bb9e9b"},{"ref":"R13","pin":"2","net":"PWM_R","wire":"8529af02a83af7db","port":"827fce691b6ad697"},{"ref":"R13","pin":"1","net":"PWM_R_MCU","wire":"39768d8d5f470274","port":"fb52ad7d36ddeda7"},{"ref":"R15","pin":"2","net":"GND","wire":"eb3999d387d92531","port":"b972a1f3bc5753c6"},{"ref":"R15","pin":"1","net":"PWM_R","wire":"cfbb27066212bfb5","port":"7773df721dcba439"}],"interfaces":[{"wire":"6daa5e1d8ae2e7f6","net":"3V3","x":280,"y":1160,"ex":135,"ey":1160},{"wire":"6f36616770957832","net":"GND","x":280,"y":1180,"ex":135,"ey":1180},{"wire":"796034a83116d681","net":"SWDIO","x":280,"y":1200,"ex":135,"ey":1200},{"wire":"1af5bfeba6310657","net":"SWDCLK","x":280,"y":1220,"ex":135,"ey":1220},{"wire":"e2472e2b545c21ec","net":"nRESET","x":280,"y":1240,"ex":135,"ey":1240},{"wire":"b1a8b2ac691e080b","net":"UART_TX","x":800,"y":1180,"ex":655,"ey":1180},{"wire":"3a77c570242023a9","net":"UART_RX","x":800,"y":1200,"ex":655,"ey":1200},{"wire":"1539e8b433d97b30","net":"GND","x":800,"y":1220,"ex":655,"ey":1220}]}];

const result={startedAt:new Date().toISOString(),pages:[],errors:[],connectivityUnchanged:false};
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
const canonicalNet=n=>n==='nRESET'?'NRESET':n;
const fail=m=>{throw new Error(m);};
const same=(a,b)=>Math.abs(a-b)<0.001;
const attrSnapshot=a=>({x:a.getState_X(),y:a.getState_Y(),rotation:a.getState_Rotation(),color:a.getState_Color(),fontName:a.getState_FontName(),fontSize:a.getState_FontSize(),bold:a.getState_Bold(),italic:a.getState_Italic(),underLine:a.getState_UnderLine(),alignMode:a.getState_AlignMode(),fillColor:a.getState_FillColor(),key:a.getState_Key(),value:a.getState_Value(),keyVisible:a.getState_KeyVisible(),valueVisible:a.getState_ValueVisible()});
async function netlist(name){
 const file=await eda.sch_ManufactureData.getNetlistFile(name,'JLCEDA');
 if(!file)fail('Actual ENET export failed: '+name);
 const data=JSON.parse(await file.text());
 if(!data.components)fail('Unexpected ENET schema');
 return {file,data};
}
function electricalSignature(d){
 const rows=Object.values(d.components).map(c=>({ref:c.props.Designator,device:c.props.Device,footprint:c.props.Footprint,bom:c.props['Add into BOM'],pcb:c.props['Convert to PCB'],mpn:c.props['Manufacturer Part'],pins:Object.entries(c.pinInfoMap).map(([pin,v])=>[pin,v.net]).sort((a,b)=>a[0].localeCompare(b[0]))}));
 rows.sort((a,b)=>a.ref.localeCompare(b.ref));return JSON.stringify(rows);
}
function oneSegment(w){
 let l=w.getState_Line();if(Array.isArray(l)&&l.length===1&&Array.isArray(l[0]))l=l[0];
 if(!Array.isArray(l)||l.length!==4||l.some(x=>typeof x!=='number'))fail('Expected one straight wire: '+w.getState_PrimitiveId());
 return l;
}
async function attrsFor(id){return await eda.sch_PrimitiveAttribute.getAll(id);}
async function netAttribute(id,expected){
 // V3.2.186 exposes native ATTR NET through the public API as key Name.
 const aa=(await attrsFor(id)).filter(a=>a.getState_Key()==='NET'||a.getState_Key()==='Name');
 if(aa.length!==1)fail('Expected exactly one wire Name/NET attr: '+id);
 if(canonicalNet(aa[0].getState_Value())!==canonicalNet(expected))fail('NET does not match reviewed wire: '+id);
 return aa[0];
}
const plans=[];
try{
 await eda.dmt_EditorControl.openDocument(DATA[0].uuid);await sleep(250);
 const before=await netlist('Butterfly-V1-before-polish');
 const signature=electricalSignature(before.data);
 if(Object.keys(before.data.components).length!==52)fail('Expected 52 electrical components before polish');
 result.beforeSignature=signature;
 // Preflight every target on all 3 pages. No mutation occurs in this loop.
 for(const pg of DATA){
  await eda.dmt_EditorControl.openDocument(pg.uuid);await sleep(200);
  const plan={uuid:pg.uuid,name:pg.name,wires:[],attrs:[],ports:[]};plans.push(plan);
  const pinByRef={};
  for(const rec of pg.parts){
   const c=await eda.sch_PrimitiveComponent.get(rec.id);if(!c)fail('Missing component '+rec.ref);
   const aa=await attrsFor(rec.id),ref=aa.find(a=>a.getState_Key()==='Designator');
   if(!ref||ref.getState_Value()!==rec.ref)fail('Wrong component ref '+rec.ref);
   const pins=await c.getAllPins();pinByRef[rec.ref]=pins;
   if(rec.value){
    const value=aa.find(a=>a.getState_Key()==='Value'),name=aa.find(a=>a.getState_Key()==='Name');
    if(!value)fail('Missing Value attr for '+rec.ref);
    const actualValue=value.getState_Value();
    const displayValue=actualValue&&String(actualValue).trim()?actualValue:rec.value;
    const xs=pins.map(p=>p.getState_X()),ys=pins.map(p=>p.getState_Y());
    const x=(Math.min(...xs)+Math.max(...xs))/2,y=Math.min(...ys)-18;
    plan.attrs.push({id:value.getState_PrimitiveId(),before:attrSnapshot(value),patch:{value:String(displayValue),valueVisible:true,keyVisible:false,x,y,rotation:0,alignMode:4,fontSize:7,fontName:'Arial',color:'#172B3A',bold:false}});
    if(name)plan.attrs.push({id:name.getState_PrimitiveId(),before:attrSnapshot(name),patch:{valueVisible:false,keyVisible:false}});
   }
  }
  for(const rec of pg.wires){
   const w=await eda.sch_PrimitiveWire.get(rec.wire);if(!w)fail('Missing reviewed wire '+rec.wire);
   const pin=pinByRef[rec.ref].find(p=>String(p.getState_PinNumber())===rec.pin);if(!pin)fail('Missing reviewed pin '+rec.ref+'.'+rec.pin);
   const x=pin.getState_X(),y=pin.getState_Y(),r=pin.getState_Rotation();
   const dx=Math.round(Math.cos(r*Math.PI/180)),dy=Math.round(Math.sin(r*Math.PI/180));
   const old=oneSegment(w),oldEnd=[x+30*dx,y+30*dy],newEnd=[x+40*dx,y+40*dy];
   const match=(a,b,c,d)=>same(old[0],a)&&same(old[1],b)&&same(old[2],c)&&same(old[3],d);
   const original=match(x,y,...oldEnd)||match(...oldEnd,x,y),already=match(x,y,...newEnd)||match(...newEnd,x,y);
   if(!original&&!already)fail('Wire path changed since review '+rec.ref+'.'+rec.pin);
   const na=await netAttribute(rec.wire,rec.net);
   const ex=newEnd[0],ey=newEnd[1];
   const patch={x:ex+(dx>=0?4:-4),y:ey+4,rotation:0,alignMode:dx<0?9:3,fontSize:7,fontName:'Arial',color:'#264F3C',bold:false,keyVisible:false,valueVisible:true};
   if(dy!==0){patch.x=ex+4;patch.y=ey+dy*4;patch.alignMode=3;}
   plan.wires.push({id:rec.wire,before:old,line:[x,y,ex,ey],net:na.getState_Value()});
   plan.attrs.push({id:na.getState_PrimitiveId(),before:attrSnapshot(na),patch});
   const port=await eda.sch_PrimitiveComponent.get(rec.port);
   if(port){
    const pa=await attrsFor(rec.port),name=pa.find(a=>a.getState_Key()==='Name'),des=pa.find(a=>a.getState_Key()==='Designator'),symbol=pa.find(a=>a.getState_Key()==='Symbol');
    if(des&&des.getState_Value())fail('Refusing to delete a real component '+rec.port);
    if(!name||canonicalNet(name.getState_Value())!==canonicalNet(rec.net)||!symbol||symbol.getState_Value()!=='7172c89380aaa3ef')fail('Unexpected port identity '+rec.port);
    plan.ports.push({id:rec.port,wire:rec.wire,net:name.getState_Value(),x:port.getState_X(),y:port.getState_Y(),rotation:port.getState_Rotation()});
   }
  }
  // Existing real copper-interface wires stay in place; only their NET text is restyled.
  for(const rec of pg.interfaces){
   const w=await eda.sch_PrimitiveWire.get(rec.wire);if(!w)fail('Missing interface wire '+rec.wire);
   const na=await netAttribute(rec.wire,rec.net);
   plan.attrs.push({id:na.getState_PrimitiveId(),before:attrSnapshot(na),patch:{x:rec.ex-4,y:rec.ey+4,rotation:0,alignMode:9,fontSize:7,fontName:'Arial',color:'#264F3C',bold:false,keyVisible:false,valueVisible:true}});
  }
 }
 // Delete one confirmed redundant GND port, then prove names still drive the same ENET.
 const trial=plans.flatMap(p=>p.ports.map(t=>({...t,page:p.uuid}))).find(t=>t.net==='GND');
 if(trial){
  await eda.dmt_EditorControl.openDocument(trial.page);await sleep(150);
  if(!await eda.sch_PrimitiveComponent.delete(trial.id))fail('Trial netport deletion failed');
  await eda.sch_Document.save();await sleep(250);
  const test=await netlist('Butterfly-V1-polish-trial');
  if(electricalSignature(test.data)!==signature){
   await eda.sch_PrimitiveComponent.createNetPort('BI',trial.net,trial.x,trial.y,trial.rotation,false);
   await eda.sch_Document.save();fail('Trial changed ENET; trial port restored; no bulk changes applied');
  }
  result.trialConnectivityUnchanged=true;
 }
 for(const pg of plans){
  await eda.dmt_EditorControl.openDocument(pg.uuid);await sleep(150);
  for(const w of pg.wires){
   // No net/name argument is supplied: only the outer endpoint changes.
   if(!await eda.sch_PrimitiveWire.modify(w.id,{line:w.line}))fail('Wire presentation edit failed '+w.id);
  }
  for(const a of pg.attrs)if(!await eda.sch_PrimitiveAttribute.modify(a.id,a.patch))fail('Attribute presentation edit failed '+a.id);
  for(const port of pg.ports){
   if(trial&&port.id===trial.id)continue;
   if(await eda.sch_PrimitiveComponent.get(port.id))if(!await eda.sch_PrimitiveComponent.delete(port.id))fail('Port deletion failed '+port.id);
  }
  await eda.sch_Document.save();
  await eda.dmt_EditorControl.zoomToAllPrimitives();
  result.pages.push({name:pg.name,wiresExtended:pg.wires.length,attributesEdited:pg.attrs.length,netportsRemoved:pg.ports.length});
 }
 await sleep(350);
 const after=await netlist('Butterfly-V1-polished');
 result.afterSignature=electricalSignature(after.data);
 if(result.afterSignature!==signature)fail('FINAL ENET CHANGED. Keep project open for diagnosis; do not update PCB. Before/after signatures are in the result file.');
 result.connectivityUnchanged=true;
 result.drc=await eda.sch_Drc.check(true,false,true);
 await eda.sys_FileSystem.saveFile(after.file);
 result.status='PASS: 52-component ENET unchanged; values and label positions updated';
}catch(e){result.errors.push(String(e));result.status='FAILED';}
result.finishedAt=new Date().toISOString();
await eda.sys_FileSystem.saveFile(new Blob([JSON.stringify(result,null,2)],{type:'application/json'}),'Butterfly-V1-polish-result.json');
await eda.sys_MessageBox.showInformationMessage(JSON.stringify({status:result.status,connectivityUnchanged:result.connectivityUnchanged,pages:result.pages,errors:result.errors}), 'Schematic polish', 'OK');
})().catch(e=>eda.sys_MessageBox.showInformationMessage(String(e),'Schematic polish error','OK'));
