// node render.js            → soldout video ; node render.js 0.6,2.6 dir → stills
const {chromium}=require('playwright'),fs=require('fs'),{execFileSync}=require('child_process'),path=require('path'),os=require('os');
const FPS=30,D=11.2;(async()=>{const st=process.argv[2]&&process.argv[2]!=='all'?process.argv[2].split(',').map(Number):null;
const dir=process.argv[3]||fs.mkdtempSync(path.join(os.tmpdir(),'so-'));fs.mkdirSync(dir,{recursive:true});
const T=st||Array.from({length:Math.round(FPS*D)},(_,i)=>i/FPS);const W=Math.min(4,os.cpus().length);const b=await chromium.launch();
await Promise.all(Array.from({length:W},async(_,w)=>{const p=await b.newPage({viewport:{width:1080,height:1920}});p.on('pageerror',e=>{console.error(e);process.exit(1)});
await p.goto('file://'+path.join(__dirname,'scene.html'));await p.evaluate(async()=>{await document.fonts.load('50px L','Aن');await document.fonts.ready;await Promise.all([...document.images].map(i=>i.decode()))});
for(let i=w;i<T.length;i+=W){await p.evaluate(t=>render(t),T[i]);await p.screenshot({path:path.join(dir,String(i).padStart(4,'0')+'.jpg'),type:'jpeg',quality:95})}}));await b.close();
if(!st){execFileSync('ffmpeg',['-y','-loglevel','error','-framerate',FPS,'-i',dir+'/%04d.jpg','-i',path.join(__dirname,'audio_f.wav'),'-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-c:v','libx264','-crf','17','-preset','medium','-c:a','aac','-b:a','192k','-af','loudnorm=I=-12:TP=-1.2:LRA=11','-ar','44100','-movflags','+faststart',path.join(__dirname,'Sold_Out_Arabic_Voix_Femme.mp4')]);fs.rmSync(dir,{recursive:true})}})();
