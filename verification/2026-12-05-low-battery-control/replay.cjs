const fs=require('node:fs'),path=require('node:path'),os=require('node:os'),vm=require('node:vm'),{createHash}=require('node:crypto'),{DatabaseSync}=require('node:sqlite'),{execFileSync,spawn}=require('node:child_process');
const out=process.argv[4]||__dirname, project=process.argv[2]||path.join(__dirname,'MB05-MCU-PWM-Verify.epro2'), lib=process.argv[3]||path.join(__dirname,'MB05-MCU-PWM-Models.elib');
const app='/Applications/嘉立创EDA(专业版).app/Contents/Resources/app', engine=process.env.MB05_ENGINE||path.join(os.homedir(),'Documents','仿生蝴蝶本地仿真','引擎/lceda-pro-sim-server');
const schDir=path.join(app,'assets','pro-sch');
const source=path.join(schDir,fs.readdirSync(schDir).find(n=>n.startsWith('3.2.')),'js','sch-main.js');
const full=fs.readFileSync(source,'utf8'), begin=full.indexOf('function _ee('),end=full.indexOf('function e2e(',begin);
if(begin<0||end<0||!full.substring(begin,end).includes('async function vee('))throw Error('Unsupported EDA version; inspect the current serializer.');
const serializer=full.slice(begin,end);
const dbs=[new DatabaseSync(lib,{readOnly:true}),new DatabaseSync(path.join(app,'assets/db/lceda-std.elib'),{readOnly:true})];
const epru=execFileSync('unzip',['-Z1',project],{encoding:'utf8'}).split('\n').find(n=>n.endsWith('.epru'));
const str=execFileSync('unzip',['-p',project,epru],{encoding:'utf8'}), docs={};let doc;
for(const l of str.trimEnd().split('\n')){let sep=l.indexOf('||'),h=JSON.parse(l.slice(0,sep)),v=JSON.parse(l.slice(sep+2,-1));if(h.type==='DOCHEAD'){doc={h:v,rows:[]};docs[v.uuid]=doc}else doc.rows.push([h,v]);}
const rows=(d,t)=>d.rows.filter(([h])=>h.type===t);
const val=(d,t)=>rows(d,t)[0][1];
function attrs(d,id){return Object.fromEntries(rows(d,'ATTR').filter(([,b])=>b.parentId===id).map(([,b])=>[b.key,b.value]));}
const sha=b=>createHash('sha256').update(b).digest('hex');
function makeScene(page){
 const groups={},coordinates=new Map;
 for(const [h,b] of rows(page,'LINE')){
  const group=b.lineGroup,label=attrs(page,group).NET;groups[group]=label;
  for(const prefix of ['start','end']){
   const xy=[b[prefix+'X'],b[prefix+'Y']].join(',');
   if(coordinates.has(xy)&&coordinates.get(xy)!==group)throw Error('shorted wire labels');
   coordinates.set(xy,group);
  }
 }
 const shapeSymbols=[],symbols={};
 function lookup(a,k){return a[k]===undefined?undefined:{value:a[k],symbolValue:a[k],blockValue:a[k]};}
 for(const [h,b] of rows(page,'COMPONENT')){
  const a=attrs(page,h.id), device=val(docs[a.Device],'META').attributes,sym=docs[a.Symbol],merged={...device,...a};
  if(merged.Symbol!==device.Symbol||b.rotation!==0)throw Error('unexpected rotation/symbol');
  const pins=[],purepins=[];
  for(const [ph,p] of rows(sym,'PIN')){
   if(p.partId!==b.partId)throw Error('Unexpected symbol part');
   const pa=attrs(sym,ph.id),origin={x:b.x+p.x,y:b.y+p.y},group=coordinates.get([origin.x,origin.y].join(','));
   if(!group)throw Error('floating pin '+a.Designator+'.'+ph.id);
   pins.push({origin,displayId:ph.id,getAttr:k=>lookup(pa,k)});purepins.push({originPin:{displayId:ph.id,num:pa['Pin Number']},net:[group],attrs:pa});
  }
  const s={pins,displayId:h.id,getAttr:k=>lookup(merged,k)};
  shapeSymbols.push(s);symbols[h.id]={displayId:h.id,attrs:merged,purepins,displaySymbolName:device.Name};
 }
 const shapeManager={docManager:{docType:'SIMULATION'},getModelMap:()=>new Map([['Symbol',shapeSymbols]])};
 return {shapeManager,symbols,groups};
}
const modelSource=async obj=>{
 const uuid=obj.getAttr('NGSpice Model').value,title=obj.getAttr('NGSpice Model Title').value;
 for(const db of dbs){const r=db.prepare('select dataStr from components where uuid=? and title=? and docType=7').get(uuid,title.toLowerCase());if(r)return r}
 throw Error('cannot resolve model '+title);
};
async function serialize(page){
 const scene=makeScene(page),settings=val(page,'NG_SETTING'),ctx={shapeManager:scene.shapeManager,pinOrderMap:{},currentSetting:settings.currentSetting,NGSimulationSetting:settings};
 const env={r3:modelSource,kc:null,Le:()=>page.h.uuid,C0:async()=>({symbols:scene.symbols,grpNetGlobalNet:scene.groups}),console:{error:(...m)=>{if(m[0]!=='simulation--interaction-init!')throw Error(m.join(' '));}},ctx};
 const netlist=await vm.runInNewContext(serializer+';vee(ctx,true)',env);
 return {netlist,probes:ctx.nodeName,mapping:Object.fromEntries(ctx.probeAndNet)};
}
function runEngine(c,tag){
 let ch=spawn(engine,[],{env:{...process.env,MB05_SELFTEST_PORTS:'1',SPICE_SCRIPTS:path.join(path.dirname(engine),'scripts')},cwd:path.dirname(engine),stdio:['ignore','pipe','pipe']});
 const log=fs.createWriteStream(path.join(out,tag+'-engine.log'));ch.stdout.pipe(log,{end:false});ch.stderr.pipe(log,{end:false});
 return new Promise((resolve,reject)=>{
  let socket,done=false,timer=setTimeout(()=>finish(new Error('Engine timeout')),14000),pending;
  function finish(err,result){if(done)return;done=true;clearTimeout(timer);clearTimeout(pending);if(socket?.readyState===1)socket.close();ch.once('exit',()=>{log.end();err?reject(err):resolve(result);});ch.kill('SIGTERM');if(ch.exitCode!==null||ch.signalCode){log.end();err?reject(err):resolve(result);}}
  ch.once('error',err=>{if(!done){done=true;clearTimeout(timer);reject(err);}});
  ch.once('exit',(code,sig)=>{if(!done){done=true;clearTimeout(timer);reject(new Error('Engine exited before reply: '+code+' '+sig));}});
  function open(){if(done)return;socket=new WebSocket('ws://127.0.0.1:51121');let connected=false;
   socket.onerror=()=>{if(!done&&!connected)pending=setTimeout(open,100)};
   socket.onopen=()=>{if(done)return;connected=true;function send(operation,params){socket.send(JSON.stringify({system:'simulation',module:'ngspice',component:'',operation,sessionId:'null',params}));}for(const n of c.probes)send('Add_ProbeNode',n);send('Start_Ngspice',{Netlist:c.netlist});};
   socket.onmessage=({data})=>{let ans=JSON.parse(data);if(ans.ngspiceErrorMes?.length){fs.writeFileSync(path.join(out,tag+'-error.json'),data);return finish(Error(JSON.stringify(ans.ngspiceErrorMes)));}
    if(!ans.ngspiceWaveVector?.length)return;
    fs.writeFileSync(path.join(out,tag+'.json'),data);
    if(ans.ngspiceWaveVector.length!==c.probes.length)return finish(Error('Missing channels'));
    finish(null,{channels:ans.ngspiceWaveVector.map(w=>[w.id,w.voltData.length]),warnings:ans.ngspiceWarningMes||[],errors:ans.ngspiceErrorMes||[]});
   };
  } pending=setTimeout(open,220);
 });
}
(async()=>{fs.mkdirSync(out,{recursive:true});
 for(const port of ['51121','17971']){try{const pid=execFileSync('/usr/sbin/lsof',['-t','-iTCP:'+port,'-sTCP:LISTEN'],{stdio:['ignore','pipe','ignore'],encoding:'utf8'}).trim();if(pid)throw Error('Independent port '+port+' is busy.');}catch(e){if(e.status!==1)throw e;}}
 const summary={method:'Final epro2 reconstructed from wire endpoint and symbol pin documents. Executed the installed EDA 3.2.186 NGspice netlist serializer in a headless harness with native project/library data. Submitted its exact netlist and ordered probes to a separate instance of the Mac-compatible LCEDA engine. No GUI actions in this check.',projectSha256:sha(fs.readFileSync(project)),modelLibrarySha256:sha(fs.readFileSync(lib)),projectFile:path.basename(project),modelLibraryFile:path.basename(lib),serializerFile:path.basename(source),editorSourceSha256:sha(full),serializedFunctionSha256:sha(serializer),engineSha256:sha(fs.readFileSync(engine)),port:51121,pages:{}};
 for(const page of Object.values(docs).filter(d=>d.h.docType==='SIMULATION').sort((a,b)=>val(a,'META').title.localeCompare(val(b,'META').title))){
  const tag='page'+(Object.keys(summary.pages).length+1),r=await serialize(page);if(!r.netlist.includes('XU1 ')||!r.netlist.includes('.subckt MB05')||!r.netlist.includes('VV1 bor_ref GND 2.88V'))throw Error('Missing circuit element');
  fs.writeFileSync(path.join(out,tag+'.cir'),r.netlist);fs.writeFileSync(path.join(out,tag+'-probes.json'),JSON.stringify({probes:r.probes,mapping:r.mapping},null,2));
  const data=await runEngine(r,tag);summary.pages[tag]={name:val(page,'META').title,...data};console.log(tag,JSON.stringify(summary.pages[tag]));
 }
 fs.writeFileSync(path.join(out,'assembly-check.json'),JSON.stringify(summary,null,2)+'\n');
})().catch(e=>{console.error(e);process.exit(1)});
