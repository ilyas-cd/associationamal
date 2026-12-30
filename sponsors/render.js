const {chromium}=require('playwright');(async()=>{const b=await chromium.launch(),p=await b.newPage({viewport:{width:1440,height:2160},deviceScaleFactor:+process.argv[3]||1});
await p.goto('file://'+__dirname+'/poster.html');await p.evaluate(()=>document.fonts.ready);await p.screenshot({path:process.argv[2],...(process.argv[2].endsWith('jpg')?{type:'jpeg',quality:94}:{})});await b.close()})()
