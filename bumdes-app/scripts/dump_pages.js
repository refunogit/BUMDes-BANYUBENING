const fs=require('fs'), path=require('path');
const {JSDOM, VirtualConsole}=require('/home/user/BUMDes-BANYUBENING/bumdes-app/node_modules/jsdom');
const webDir='/home/user/BUMDes-BANYUBENING/bumdes-app/web';
const read=p=>fs.readFileSync(path.join(webDir,p),'utf8');
(async()=>{
  const vc=new VirtualConsole(); vc.on('jsdomError',e=>console.log('JSDOM ERR:',e.message)); vc.on('error',(...a)=>console.log('CONSOLE ERR:',...a));
  const dom=new JSDOM(read('index.html').replace(/<script[^>]*><\/script>/g,''),{url:'http://127.0.0.1:8765/',runScripts:'outside-only',pretendToBeVisual:true,virtualConsole:vc});
  const {window}=dom;
  window.fetch=async (u,o)=>{ const r = await fetch('http://127.0.0.1:8765'+u,o); const t = await r.text(); return { ok:r.ok, status:r.status, json: async()=>JSON.parse(t), text: async()=>t }; };
  ['js/vendor.js','js/icons.js','js/ui.js','js/pages.js','js/pages2.js','js/pages3.js','js/pages4.js','js/kasir.js','js/app.js'].forEach(f=>{try{window.eval(read(f))}catch(e){console.log('EVAL',f,e.message)}});
  window.document.getElementById('login-username').value='admin';
  window.document.getElementById('login-password').value='admin123';
  window.document.getElementById('login-form').dispatchEvent(new window.Event('submit'));
  await new Promise(r=>setTimeout(r,2000));
  for (const route of ['#/kas','#/pelanggan','#/pln','#/neraca-saldo']) {
    window.location.hash=route; await new Promise(r=>setTimeout(r,2000));
    const txt=(window.document.getElementById('page-root').textContent||'').replace(/\s+/g,' ').trim();
    console.log('\n=====',route,'len',txt.length,'\n',txt.slice(0,900));
  }
  process.exit(0);
})();
