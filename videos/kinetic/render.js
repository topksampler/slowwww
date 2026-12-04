const {chromium}=require('playwright');const fs=require('fs');const path=require('path');
(async()=>{const fps=+process.argv[2]||30, stills=process.argv[3];
 const b=await chromium.launch();const p=await b.newPage({viewport:{width:1280,height:720}});
 await p.goto('file://'+path.resolve('scene.html'));
 const total=await p.evaluate(d=>build(d),JSON.parse(fs.readFileSync('timing.json')));
 await p.evaluate(async()=>{await document.fonts.ready;await Promise.all([...document.images].map(i=>i.decode().catch(()=>{})));
   await document.fonts.load('700 40px Oswald');await document.fonts.load('600 40px Newsreader');await document.fonts.load('40px Kalam');});
 const st=await p.evaluate(()=>starts);console.log('starts',st.map(x=>x.toFixed(2)).join(' '),'total',total.toFixed(2));
 if(stills){fs.mkdirSync('stills',{recursive:true});for(const t of stills.split(',')){await p.evaluate(t=>setTime(t),+t);await p.screenshot({path:`stills/s${t}.png`});}await b.close();return;}
 fs.rmSync('frames',{recursive:true,force:true});fs.mkdirSync('frames');
 const n=Math.ceil(total*fps);
 for(let i=0;i<n;i++){await p.evaluate(t=>setTime(t),i/fps);await p.screenshot({path:`frames/f${String(i).padStart(5,'0')}.jpg`,type:'jpeg',quality:92});}
 console.log('frames',n);await b.close();})();
