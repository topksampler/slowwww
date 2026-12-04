// node render.js <workdir> [fps] [--stills]
const {chromium}=require('playwright');const fs=require('fs');const path=require('path');
(async()=>{const dir=path.resolve(process.argv[2]), fps=+(process.argv[3]||30), stillsOnly=process.argv.includes('--stills');
 const rd=f=>fs.existsSync(path.join(dir,f))?JSON.parse(fs.readFileSync(path.join(dir,f))):undefined;
 const b=await chromium.launch();const p=await b.newPage({viewport:{width:1920,height:1080}});
 await p.goto('file://'+path.join(__dirname,'page.html')+'?scene='+encodeURIComponent('file://'+path.join(dir,'scene.js')));
 await p.evaluate(async()=>{for(const f of ['40px Kalam','700 40px Kalam','800 40px Inter','40px PermanentMarker','40px CaveatBrush','40px Shrikhand','40px Bungee','40px RubikMonoOne','italic 40px NewsreaderI','40px PatrickHand'])await document.fonts.load(f);});
 const total=await p.evaluate(([t,pl])=>K.build(t,pl),[rd('timing.json'),{camera:rd('camera.json'),look:rd('look.json')}]);
 fs.writeFileSync(path.join(dir,'events.json'),JSON.stringify(await p.evaluate(()=>K.events())));
 const nb=await p.evaluate(()=>K.beats.length);const issues=[];
 fs.mkdirSync(path.join(dir,'stills'),{recursive:true});
 for(let i=0;i<nb;i++){issues.push(...await p.evaluate(i=>K.check(i),i));await p.screenshot({path:path.join(dir,'stills',`beat-${String(i).padStart(2,'0')}.jpg`),type:'jpeg',quality:85});}
 fs.writeFileSync(path.join(dir,'checks.json'),JSON.stringify(issues,null,1));
 console.log(JSON.stringify({total,beats:nb,issues:issues.length}));
 if(stillsOnly){await b.close();return;}
 const fd=process.env.FRAMES_DIR||path.join(dir,'frames');fs.rmSync(fd,{recursive:true,force:true});fs.mkdirSync(fd);
 const n=Math.ceil((total+0.5)*fps);
 for(let i=0;i<n;i++){await p.evaluate(t=>K.setTime(t),i/fps);await p.screenshot({path:path.join(fd,`f${String(i).padStart(5,'0')}.jpg`),type:'jpeg',quality:90});}
 console.log('frames',n);await b.close();})();
