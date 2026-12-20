// Renders every design in banners/html to a print PDF (exact mm size at the given scale) and a PNG preview.
const {chromium}=require('playwright');const fs=require('fs');const path=require('path');
(async()=>{
  const dir=path.join(__dirname,'html'), out=path.join(__dirname,'print'), prev=path.join(__dirname,'preview');
  fs.mkdirSync(out,{recursive:true});fs.mkdirSync(prev,{recursive:true});
  const list=JSON.parse(fs.readFileSync(path.join(dir,'manifest.json')));
  const b=await chromium.launch();
  for(const m of list){
    const wmm=m.w/m.scale, hmm=m.h/m.scale;
    const p=await b.newPage({viewport:{width:Math.round(1600*Math.min(1,m.w/m.h)),height:Math.round(1600*Math.min(1,m.h/m.w))}});
    await p.goto('file://'+path.join(dir,m.name+'.html'));
    await p.evaluate(()=>Promise.all(['700 100px Pacifico','600 100px Fredoka','400 100px Lobster','900 100px Cinzel','400 100px "Grand Hotel"','700 100px Fredoka','600 100px Fredoka','700 100px "Dancing Script"','800 100px "Noto Kufi Arabic"','700 100px "Noto Kufi Arabic"'].map(f=>document.fonts.load(f,'Aaبم'))).then(()=>document.fonts.ready));
    await p.waitForTimeout(300);
    await p.screenshot({path:path.join(prev,m.name+'.png')});
    const suffix=m.scale>1?`_echelle_1-${m.scale}`:'';
    await p.pdf({path:path.join(out,m.name+suffix+'.pdf'),width:wmm+'mm',height:hmm+'mm',printBackground:true,pageRanges:'1'});
    console.log('ok',m.name,`${wmm}x${hmm}mm`);
    await p.close();
  }
  await b.close();
})();
