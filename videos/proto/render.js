const {chromium}=require('playwright');const fs=require('fs');const path=require('path');
(async()=>{const fps=+process.argv[2]||24, only=process.argv[3];
 const b=await chromium.launch();const p=await b.newPage({viewport:{width:1280,height:720}});
 await p.goto('file://'+path.resolve('scene.html'));await p.evaluate(()=>document.fonts.ready);
 await p.evaluate(async()=>{await document.fonts.load('40px Kalam');await document.fonts.load('700 40px Kalam');await document.fonts.load('800 40px Inter');});
 const total=await p.evaluate(d=>build(d),JSON.parse(fs.readFileSync('durs.json')));
 fs.mkdirSync('frames',{recursive:true});
 if(only){await p.evaluate(t=>setTime(t),+only);await p.screenshot({path:'still.png'});await b.close();return;}
 const n=Math.ceil((total+1.5)*fps);
 for(let i=0;i<n;i++){await p.evaluate(t=>setTime(t),i/fps);
   await p.screenshot({path:`frames/f${String(i).padStart(5,'0')}.jpg`,type:'jpeg',quality:92});}
 console.log('frames',n);await b.close();})();
