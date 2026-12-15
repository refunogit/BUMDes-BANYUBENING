/* Uji alur lanjutan: BON, QRIS, PLN, banner, shift, invoice save+pdf */
const fs=require('fs'),path=require('path');
const {JSDOM,VirtualConsole}=require('/home/user/BUMDes-BANYUBENING/bumdes-app/node_modules/jsdom');
const webDir=path.join(__dirname,'..','web'); const read=p=>fs.readFileSync(path.join(webDir,p),'utf8');
const BASE='http://127.0.0.1:8765'; const errors=[];
(async()=>{
  const vc=new VirtualConsole(); vc.on('jsdomError',e=>errors.push('jsdom: '+e.message)); vc.on('error',(...a)=>errors.push('console: '+a.join(' ')));
  const dom=new JSDOM(read('index.html').replace(/<script[^>]*><\/script>/g,''),{url:BASE+'/',runScripts:'outside-only',pretendToBeVisual:true,virtualConsole:vc});
  const {window}=dom;
  window.fetch=async (u,o)=>{const r=await fetch(BASE+u,o);const t=await r.text();return{ok:r.ok,status:r.status,json:async()=>JSON.parse(t),text:async()=>t}};
  ['js/vendor.js','js/icons.js','js/ui.js','js/pages.js','js/pages2.js','js/pages3.js','js/pages4.js','js/kasir.js','js/app.js'].forEach(f=>{try{window.eval(read(f))}catch(e){errors.push(`eval ${f}: ${e.message}`)}});
  const sleep=ms=>new Promise(r=>setTimeout(r,ms));
  const doc=window.document, root=()=>doc.getElementById('page-root'), modal=()=>doc.getElementById('modal-root');
  const overlay=()=>doc.getElementById('overlay-root');
  const uiAll=()=>{ const a=doc.getElementById('modal-root'), b=doc.getElementById('overlay-root'); return {a,b}; };
  const q=(sel)=>{ for(const c of [doc.getElementById('modal-root'), doc.getElementById('overlay-root'), doc.getElementById('page-root')]){ const el=c&&c.querySelector(sel); if(el) return el; } return null; };
  const qa=(sel)=>{ const out=[]; for(const c of [doc.getElementById('modal-root'), doc.getElementById('overlay-root'), doc.getElementById('page-root')]){ if(c) out.push(...c.querySelectorAll(sel)); } return out; };
  const txt=el=>(el.textContent||'').replace(/\s+/g,' ').trim();
  doc.getElementById('login-username').value='admin'; doc.getElementById('login-password').value='admin123';
  doc.getElementById('login-form').dispatchEvent(new window.Event('submit'));
  await sleep(1800);

  // helper: pilih tab pembayaran di kasir
  async function gotoKasir(){
    window.location.hash='#/kasir'; await sleep(1500);
  }
  async function addFirstProduct(){
    const t=root().querySelectorAll('[data-product]'); if(t.length){t[0].click(); await sleep(250);}
    return t.length;
  }

  // --- A. BON (butuh pelanggan terdaftar)
  await gotoKasir(); await addFirstProduct();
  const bonTab=Array.from(root().querySelectorAll('[data-pay]')).find(b=>/bon/i.test(b.textContent));
  console.log('tab BON ada:', !!bonTab);
  if(bonTab){ bonTab.click(); await sleep(500);
    const pick=root().querySelector('[data-customer], select[name=customer_id], [data-bon-customer]');
    console.log('  pemilih pelanggan BON:', !!pick, pick? pick.tagName : '');
    const btn=root().querySelector('[data-checkout]');
    if(pick && pick.tagName==='SELECT' && pick.options.length>1) pick.value=pick.options[1].value;
    if(btn){ btn.click(); await sleep(2000); console.log('  hasil BON:', txt(modal()).slice(0,120)||'(kosong)'); modal().innerHTML=''; }
  }

  // --- B. QRIS popup
  await gotoKasir(); await addFirstProduct();
  const qrisTab=Array.from(root().querySelectorAll('[data-pay]')).find(b=>/qris/i.test(b.textContent));
  if(qrisTab){ qrisTab.click(); await sleep(300); const btn=root().querySelector('[data-checkout]'); if(btn){ btn.click(); await sleep(900); console.log('popup QRIS:', txt(modal()).slice(0,110)||'(kosong)'); modal().innerHTML=''; } }
  else console.log('tab QRIS: tidak ditemukan');

  // --- C. Loket PLN: cari IDPEL lalu hitung
  await gotoKasir();
  const plnTile=root().querySelector('[data-special=pln], [data-pln], [data-tile=pln]') || Array.from(root().querySelectorAll('[data-tile]')).find(x=>/pln/i.test(x.textContent));
  console.log('tile PLN:', !!plnTile);
  if(plnTile){ plnTile.click(); await sleep(600);
    const inp=q('[data-idpel]');
    console.log('  input IDPEL:', !!inp);
    if(inp){ inp.value='530112345682'; const find=q('[data-idpel-find]'); if(find) find.click(); await sleep(1800);
      console.log('  hasil cari:', (txt(doc.getElementById('modal-root')).match(/530112345682|NAMA[^|]{0,40}/)||['(tidak tampil)'])[0]);
      const picks=qa('[data-pick]'); console.log('  kandidat pelanggan:', picks.length);
      if(picks[0]){ picks[0].click(); await sleep(1500); }
      const tag=q('[data-f-tagihan]'); if(tag){ tag.value='180000'; tag.dispatchEvent(new window.Event('change')); await sleep(1200); }
      console.log('  ringkasan PLN:', txt(q('[data-pln-summary]')||{textContent:'(tidak tampil)'}).slice(0,150));
      const addBtn=q('[data-add-pln]'); if(addBtn){ addBtn.click(); await sleep(900); console.log('  keranjang PLN subtotal:', txt(root().querySelector('[data-subtotal]')||{textContent:'?'})); }
    }
  }

  // --- D. Banner kalkulator
  await gotoKasir();
  const bannerTile=root().querySelector('[data-special=banner], [data-banner]') || Array.from(root().querySelectorAll('[data-tile]')).find(x=>/banner/i.test(x.textContent));
  console.log('tile Banner:', !!bannerTile);
  if(bannerTile){ bannerTile.click(); await sleep(600);
    const p=q('[name=length],[data-b-length]'), l=q('[name=width],[data-b-width]');
    if(p&&l){ p.value='200'; l.value='100'; p.dispatchEvent(new window.Event('input')); l.dispatchEvent(new window.Event('input')); await sleep(1200); }
    const total=q('[data-b-summary]');
    console.log('  ringkasan banner:', total? txt(total).slice(0,150) : '(tidak tampil)');
    const addBtn=q('[data-add-banner]'); if(addBtn){ addBtn.click(); await sleep(800); console.log('  keranjang banner:', txt(root().querySelector('[data-subtotal]')||{textContent:'?'})); }
    modal().innerHTML='';
  }

  // --- E. Shift kasir
  const shiftBtn=root().querySelector('[data-shift-info]');
  console.log('tombol shift:', !!shiftBtn);
  if(shiftBtn){ shiftBtn.click(); await sleep(900); console.log('modal shift:', txt(modal()).slice(0,140)||'(kosong)'); modal().innerHTML=''; }

  // --- F. Invoice Pemdes: isi editor lalu simpan draft + PDF
  window.location.hash='#/piutang'; await sleep(1800);
  const invTab=Array.from(root().querySelectorAll('[data-tab]')).find(t=>/invoice/i.test(t.textContent));
  if(invTab){ invTab.click(); await sleep(800); }
  const newBtn=root().querySelector('[data-new-invoice]');
  if(newBtn){ newBtn.click(); await sleep(1500);
    const sampai=q('[name=recipient]');
    console.log('editor: field penerima', !!sampai);
    const preview=q('[data-inv-preview]');
    console.log('preview F4 render:', !!preview, preview? txt(preview).slice(0,70):'-');
    const pdfBtn=q('[data-inv-pdf]');
    console.log('tombol PDF F4:', !!pdfBtn);
    // tambah satu baris item lalu isi harga
    const addRow=q('[data-inv-add-row]'); if(addRow){ addRow.click(); await sleep(700); }
    const nameInp=q('[data-item-name],[data-inv-items] input'); if(nameInp){ nameInp.value='Sewa Tenda Kegiatan Desa'; nameInp.dispatchEvent(new window.Event('input')); }
    const priceInp=Array.from(qa('[data-inv-items] input')).find(i=>/price|harga/i.test(i.getAttribute('data-item')||'')||i.inputMode==='numeric');
    const nums=Array.from(qa('[data-inv-items] input[inputmode=numeric]'));
    const pIn=q('[data-item-price]'); const qIn=q('[data-item-qty]');
    if(pIn){ pIn.value='750000'; pIn.dispatchEvent(new window.Event('input')); }
    if(qIn){ qIn.value='1'; qIn.dispatchEvent(new window.Event('input')); }
    await sleep(800);
    console.log('item baris:', qa('[data-inv-items] input').length, '| preview total:', txt(q('[data-inv-preview]')).match(/Rp[\s\d.]+/g)?.slice(-3).join(' | '));
    if(pdfBtn){ pdfBtn.click(); await sleep(3500); console.log('hasil simpan+PDF:', txt(doc.getElementById('toast-root')).slice(0,120)||'(tidak ada toast)'); }
    const closeBtn=q('[data-inv-close]'); if(closeBtn) closeBtn.click();
  }

  console.log('\nERRORS:', errors.length); errors.slice(0,10).forEach(e=>console.log(' -',e.slice(0,220)));
  process.exit(0);
})();
