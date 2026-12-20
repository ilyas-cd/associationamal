// Renders qa/html/*.html to qa/png/*.png at exact Instagram sizes.
const {chromium}=require('playwright');const fs=require('fs');const path=require('path');
(async()=>{
  const base=process.argv[2]?path.join(__dirname,process.argv[2]):__dirname;const dir=path.join(base,'html'),out=path.join(base,'png');fs.mkdirSync(out,{recursive:true});
  const list=JSON.parse(fs.readFileSync(path.join(dir,'manifest.json')));
  const b=await chromium.launch();
  for(const m of list){
    const p=await b.newPage({viewport:{width:m.w,height:m.h}});
    await p.goto('file://'+path.join(dir,m.name+'.html'));
    await p.evaluate(()=>Promise.all(['900 60px "Noto Kufi Arabic"','800 60px "Noto Kufi Arabic"','700 60px Tajawal','600 30px Fredoka'].map(f=>document.fonts.load(f,'سؤال a'))).then(()=>document.fonts.ready));
    await p.waitForTimeout(200);
    await p.screenshot({path:path.join(out,m.name+'.png')});
    await p.close();
  }
  await b.close();console.log('ok',list.length);
})();
