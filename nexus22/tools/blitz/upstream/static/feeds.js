'use strict';
// Reuse the safe text-only DOM helpers in app.js. Feed strings never become HTML.
(() => {
 let state={feeds:[],articles:[]}, selected=new Set(), page=0, loading=false, loaded=false, editId=null, importFeed=null, basePrompt='', aiConfig={model:'',model_alias:'',configured:false}, pendingRecord=null;
 const PAGE=20;
 const requestId=()=>window.CBClipboard.requestId();
 const fmt=stamp=>{if(!stamp)return 'Tanggal tidak tersedia';const d=new Date(stamp);return Number.isNaN(d.getTime())?'Tanggal tidak tersedia':new Intl.DateTimeFormat('id-ID',{dateStyle:'medium',timeStyle:'short',timeZone:'Asia/Jakarta'}).format(d)+' WIB';};
 const notice=(text,kind='')=>{$('feedStatus').textContent=text;$('feedStatus').className='feed-notice '+kind;};
 async function api(path,body){const r=await fetch(path,body===undefined?{}:{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});let data;try{data=await r.json();}catch(e){throw Error('Respons server tidak dapat dibaca.');}if(!r.ok)throw Error(data.error||'Permintaan gagal.');return data;}
 function setState(data){state=data;const ids=new Set(state.articles.map(a=>a.id));selected=new Set([...selected].filter(id=>ids.has(id)));renderAll();}
 function setLoading(value){loading=value;renderAll();}
 function show(view){$('generatorView').hidden=view!=='generator';$('feedsView').hidden=view!=='feeds';$('settingsView').hidden=view!=='settings';for(const [id,active] of [['navGenerator',view==='generator'],['navFeeds',view==='feeds'],['navSettings',view==='settings']]){$(id).classList.toggle('active',active);if(active)$(id).setAttribute('aria-current','page');else $(id).removeAttribute('aria-current');}if(view==='feeds')load();if(view==='generator')prepareDefaultPrompt();if(view==='settings'&&window.CBSettings)window.CBSettings.load(true);}
 window.addEventListener('cb:documents-changed',()=>{basePrompt='';renderSelection();});
 async function load(){if(loading)return;basePrompt='';setLoading(true);try{const [data,p,t]=await Promise.all([api('./api/feeds'),fetch('./api/prompt'),fetch('./api/template')]);if(!p.ok||!t.ok)throw Error('Instruksi AI tidak tersedia.');basePrompt=await p.text()+'\n\nTEMPLATE MARKDOWN:\n'+await t.text();try{aiConfig=await api('./api/ai-config');$('geminiModel').textContent=(aiConfig.model_alias||aiConfig.model)+' · '+(aiConfig.configured?'API key siap':'GEMINI_API_KEY belum diatur');}catch(configError){aiConfig={model:'',model_alias:'',configured:false};$('geminiModel').textContent='Konfigurasi tidak tersedia';}loaded=true;setState(data);notice(state.articles.length?'Data lokal dimuat. Klik Perbarui feed untuk mengambil berita terbaru.':'Belum ada berita di cache. Klik Perbarui feed untuk mengambil berita.');}catch(e){notice(e.message,'error');}finally{setLoading(false);}}
 function activeArticles(){return state.articles.filter(a=>a.active_feed_ids.length);}
 function currentArticles(){const mode=$('historyFilter').value, feed=$('feedFilter').value, q=$('feedSearch').value.trim().toLocaleLowerCase('id');return state.articles.filter(a=>{if(mode==='used'?!a.selected_count:(!a.active_feed_ids.length||(mode==='unused'&&a.selected_count)))return false;if(feed&&!a.active_feed_ids.includes(Number(feed)))return false;return !q||(a.title+' '+a.source+' '+a.url+' '+state.feeds.filter(f=>a.active_feed_ids.includes(f.id)).map(f=>f.source).join(' ')).toLocaleLowerCase('id').includes(q);});}
 function renderAll(){const active=activeArticles();$('feedActive').textContent=state.feeds.filter(f=>f.is_active).length;$('feedTotal').textContent=state.feeds.length+' sumber terdaftar';$('articleTotal').textContent=active.length;$('unusedTotal').textContent=active.filter(a=>!a.selected_count).length;$('historyTotal').textContent=state.articles.filter(a=>a.selected_count).length;$('refreshFeeds').disabled=loading||!state.feeds.some(f=>f.is_active);$('saveFeed').disabled=loading;$('navSelected').hidden=!selected.size;$('navSelected').textContent=selected.size;
 const filter=$('feedFilter'), old=filter.value;filter.replaceChildren(new Option('Semua sumber',''));state.feeds.filter(f=>f.is_active).forEach(f=>filter.append(new Option(f.source,String(f.id))));if([...filter.options].some(o=>o.value===old))filter.value=old;
 renderFeeds();renderArticles();renderSelection();}
 function renderFeeds(){
  const root=$('feedRows');root.replaceChildren();
  if(!state.feeds.length)root.append(element('p','feed-empty','Belum ada feed. Tambahkan sumber baru.'));
  const methods={primary:'URL utama',fallback:'URL alternatif',manual:'Impor XML'};
  state.feeds.forEach(f=>{
   const info=element('div'),head=element('div','meta');
   add(head,element('strong','',f.source+' '),pill(f.is_active?'AKTIF':'NONAKTIF',f.is_active?'green':'blue'));
   add(info,head,element('p','',f.url));
   if(f.fallback_url)info.append(element('p','','Alternatif: '+f.fallback_url));
   info.append(element('p','',f.last_success?'Data terakhir: '+fmt(f.last_success)+(f.last_method?' · '+(methods[f.last_method]||f.last_method):''):'Belum berhasil diperbarui'));
   if(f.error)info.append(element('p','feed-error','Refresh otomatis gagal '+fmt(f.last_checked)+': '+f.error));
   else if(f.primary_error)info.append(element('p','feed-warning','URL utama gagal: '+f.primary_error));
   const actions=element('div','feed-row-actions');
   const edit=element('button','btn','Edit'),toggle=element('button','btn',f.is_active?'Nonaktifkan':'Aktifkan'),del=element('button','btn danger','Hapus'),imp=element('button','btn','Impor XML'),upd=element('button','btn primary','Perbarui');
   [edit,toggle,del,imp,upd].forEach(b=>b.disabled=loading);imp.disabled=loading||!f.is_active;upd.disabled=loading||!f.is_active;
   const open=element('a','btn','Buka feed');open.href=f.url;open.target='_blank';open.rel='noopener noreferrer';
   edit.onclick=()=>{editId=f.id;$('feedName').value=f.source;$('feedUrl').value=f.url;$('feedFallback').value=f.fallback_url||'';$('feedEnabled').checked=f.is_active;$('saveFeed').textContent='Simpan perubahan';$('cancelFeedEdit').hidden=false;$('feedName').focus();};
   toggle.onclick=()=>mutate('./api/feeds/save',{id:f.id,source:f.source,url:f.url,fallback_url:f.fallback_url,is_active:!f.is_active},'Status feed diperbarui.');
   del.onclick=()=>{if(confirm('Hapus feed '+f.source+'? Riwayat isu tetap disimpan.'))mutate('./api/feeds/delete',{id:f.id},'Feed dihapus; riwayat tetap tersedia.',()=>{if(editId===f.id)resetForm();});};
   imp.onclick=()=>{importFeed=f;$('feedXmlFile').value='';$('feedXmlFile').click();};
   upd.onclick=()=>refreshFeed(f);
   add(actions,open,upd,imp,edit,toggle,del);root.append(add(element('div','feed-row'),info,actions));
  });
 }
 $('feedXmlFile').onchange=async()=>{
  const f=importFeed,file=$('feedXmlFile').files[0];importFeed=null;$('feedXmlFile').value='';
  if(!file||!f||loading)return;
  if(!file.size||file.size>2*1024*1024){notice('File XML kosong atau melebihi 2 MB.','error');return;}
  const base=prompt('URL sumber XML (untuk tautan relatif). Gunakan URL feed asli atau URL alternatif resmi:',f.url);if(base===null)return;
  setLoading(true);const progress=window.CBProgress.begin('Impor XML');
  try{
   progress.update(10,'Membaca file XML...');const bytes=new Uint8Array(await file.arrayBuffer());let binary='';for(let i=0;i<bytes.length;i+=16384)binary+=String.fromCharCode(...bytes.subarray(i,i+16384));
   progress.update(35,'Mengurai dan menyimpan feed...');const data=await api('./api/feeds/import',{id:f.id,xml_base64:btoa(binary),base_url:base.trim()});
   setState(data);progress.success();notice(`Impor ${f.source}: ${data.import.count} artikel valid, ${data.import.added} isu baru. Riwayat tetap tersedia.`,'ok');
  }catch(e){progress.fail(e.message);notice(e.message,'error');}finally{setLoading(false);}
 };
 function renderArticles(){const rows=currentArticles(), total=Math.max(1,Math.ceil(rows.length/PAGE));page=Math.min(page,total-1);const root=$('feedList');root.replaceChildren();if(!rows.length)root.append(element('div','feed-empty',loaded?'Tidak ada isu sesuai filter. Perbarui feed atau ubah filter.':'Data belum tersedia.'));rows.slice(page*PAGE,(page+1)*PAGE).forEach(a=>{const check=element('input');check.type='checkbox';check.checked=selected.has(a.id);check.disabled=loading||!!pendingRecord;check.setAttribute('aria-label','Pilih isu: '+a.title);check.onchange=()=>{if(check.checked)selected.add(a.id);else selected.delete(a.id);renderAll();};const item=element('article','feed-item'+(check.checked?' chosen':'')), body=element('div'), meta=element('div','meta');const names=state.feeds.filter(f=>a.active_feed_ids.includes(f.id)).map(f=>f.source);add(meta,element('strong','',names.length?names.join(' / '):a.source),element('span','',fmt(a.published)),pill(a.selected_count?'PERNAH DIPILIH':'BELUM DIPILIH',a.selected_count?'orange':'green'));const link=element('a','',a.title);try{const u=new URL(a.url);if(['http:','https:'].includes(u.protocol)){link.href=u.href;link.target='_blank';link.rel='noopener noreferrer';}}catch(e){}add(body,meta,add(element('h3'),link));if(a.selected_count)body.append(element('p','history-label','Terakhir dipilih: '+fmt(a.last_selected)+' · '+a.selected_count+' kali'));add(item,check,body);root.append(item);});$('articlePage').textContent=rows.length?`${page*PAGE+1}–${Math.min(rows.length,(page+1)*PAGE)} dari ${rows.length}`:'0 isu';$('prevArticles').disabled=page===0;$('nextArticles').disabled=page>=total-1;}
 function renderSelection(){const root=$('selectionList');root.replaceChildren();$('selectionCount').textContent=selected.size+' isu dipilih';$('clearSelection').disabled=loading||!selected.size||!!pendingRecord;$('copySelectedPrompt').disabled=loading||!selected.size||!basePrompt||!!pendingRecord;$('generateMarkdown').disabled=loading||!selected.size||!basePrompt||!aiConfig.model||!aiConfig.configured||!!pendingRecord;$('recordRetry').hidden=!pendingRecord;$('retryRecord').disabled=loading;if(pendingRecord)$('recordRetryText').textContent=pendingRecord.action==='generate'?'Berkas Markdown sudah diunduh, tetapi riwayat belum tersimpan.':'Instruksi sudah disalin, tetapi riwayat belum tersimpan.';if(!selected.size)root.append(element('div','feed-empty','Centang isu dari daftar. Pilihan tetap tersedia saat berpindah menu atau filter.'));[...selected].forEach(id=>{const a=state.articles.find(x=>x.id===id);if(!a)return;const info=add(element('div'),element('strong','',a.title),element('div','meta',a.source+(a.selected_count?' · Pernah dipilih':'')));const remove=element('button','btn','Hapus');remove.disabled=loading||!!pendingRecord;remove.onclick=()=>{selected.delete(id);renderAll();};root.append(add(element('div','selected-item'),info,remove));});}
 function resetForm(){editId=null;$('feedForm').reset();$('saveFeed').textContent='Tambah feed';$('cancelFeedEdit').hidden=true;}
 async function mutate(path,body,success,after){if(loading)return;setLoading(true);try{setState(await api(path,body));if(after)after();notice(success,'ok');}catch(e){notice(e.message,'error');}finally{setLoading(false);}}
 $('navGenerator').onclick=()=>show('generator');$('navFeeds').onclick=()=>show('feeds');$('navSettings').onclick=()=>show('settings');$('manageFeeds').onclick=()=>{$('feedManager').hidden=!$('feedManager').hidden;};$('closeManager').onclick=()=>{$('feedManager').hidden=true;};$('cancelFeedEdit').onclick=resetForm;
 $('feedForm').onsubmit=e=>{e.preventDefault();mutate('./api/feeds/save',{id:editId,source:$('feedName').value,url:$('feedUrl').value,fallback_url:$('feedFallback').value.trim(),is_active:$('feedEnabled').checked},'Konfigurasi feed disimpan.',resetForm);};
 async function runRefresh(body,label,totalLabel){
  if(loading)return null;
  setLoading(true);notice(label+' Mengambil RSS/Atom dari sumber. Proses dapat lebih lama jika sumber gagal. Cache lama tetap tersedia.');
  const progress=window.CBProgress.begin(label.replace(/\.$/,'')),token=requestId();let finished=false;let timer;
  const poll=async()=>{try{const r=await api('./api/feeds/progress?id='+encodeURIComponent(token));if(!finished&&r.active&&r.total>0)progress.update(Math.min(95,Math.round(r.done/r.total*95)),`${r.done} dari ${r.total} ${totalLabel} selesai`);}catch(e){}finally{if(!finished)timer=setTimeout(poll,800);}};
  poll();
  try{const data=await api('./api/feeds/refresh',{...body,progress_id:token});setState(data);progress.success('Pembaruan feed selesai');return data;}
  catch(e){progress.fail(e.message);notice(e.message,'error');return null;}
  finally{finished=true;clearTimeout(timer);setLoading(false);}
 }
 function refreshSummary(data,label){
  if(!data||!data.refresh)return;
  const failed=data.refresh.results.filter(r=>r.error),fallback=data.refresh.results.filter(r=>r.method==='fallback'),ok=data.refresh.results.length-failed.length;
  notice(`${label}: ${data.refresh.added} isu baru. ${ok} feed berhasil, ${failed.length} gagal.`+(fallback.length?' '+fallback.length+' melalui URL alternatif.':'')+(failed.length?' Gagal: '+failed.map(f=>f.source).join(', ')+'. Detail tersedia di Kelola sumber feed.':''),failed.length?'error':'ok');
 }
 async function refreshFeed(f){const data=await runRefresh({id:f.id},`Perbarui ${f.source}.`,'sumber');refreshSummary(data,'Perbarui '+f.source);}
 $('refreshFeeds').onclick=async()=>{const data=await runRefresh({},'Perbarui semua feed.','sumber');refreshSummary(data,'Perbarui semua feed');};
 ['feedSearch','feedFilter','historyFilter'].forEach(id=>$(id).addEventListener(id==='feedSearch'?'input':'change',()=>{page=0;renderArticles();}));$('prevArticles').onclick=()=>{page--;renderArticles();};$('nextArticles').onclick=()=>{page++;renderArticles();};$('clearSelection').onclick=()=>{selected.clear();renderAll();};
 async function record(){if(!pendingRecord||loading)return;const action=pendingRecord.action||'copy',payload={ids:pendingRecord.ids,request_id:pendingRecord.request_id};setLoading(true);try{const data=await api('./api/feeds/record',payload);pendingRecord=null;selected.clear();setState(data);notice(action==='generate'?'Dokumen Markdown berhasil diunduh dan riwayat pemilihan tersimpan.':'Instruksi AI disalin dan riwayat pemilihan tersimpan.','ok');toast(action==='generate'?'Berkas Markdown dibuat; riwayat tersimpan.':'Instruksi AI + isu pilihan disalin.');}catch(e){notice((action==='generate'?'Berkas Markdown sudah diunduh':'Instruksi sudah disalin')+', tetapi riwayat belum tersimpan: '+e.message,'error');}finally{setLoading(false);}}
 $('copySelectedPrompt').onclick=async()=>{
  if(loading||!selected.size||pendingRecord)return;
  const ids=[...selected], articles=ids.map(id=>state.articles.find(a=>a.id===id));
  if(articles.some(a=>a.selected_count)&&!confirm('Ada isu yang pernah dipilih. Lanjutkan untuk perkembangan baru?'))return;
  const metadata={edisi:$('promptEdition').value.trim()||null,tanggal:$('promptDate').value||null,isu:articles.map(a=>({judul:a.title,sumber:a.source,url:a.url,tanggal_publikasi:a.published,pernah_dipilih:!!a.selected_count}))};
  const prompt=window.CBAIGenerator.buildPrompt(basePrompt,metadata);
  const request={ids,request_id:requestId()};
  setLoading(true);
  const copied=await window.CBClipboard.copy(prompt);
  setLoading(false);
  if(copied.ok){pendingRecord={...request,action:'copy'};await record();return;}
  notice('Clipboard otomatis tidak tersedia. Salin teks melalui kotak bantuan; riwayat baru dicatat setelah Anda mengonfirmasi penyalinan.','error');
  window.CBClipboard.showManual(prompt,{
   title:'Salin instruksi AI + isu pilihan',
   description:'Browser tidak memberikan akses clipboard otomatis. Klik Pilih semua teks, tekan Ctrl+C (Windows/Linux) atau Cmd+C (macOS), lalu klik Saya sudah menyalin agar riwayat isu tersimpan.',
   confirmLabel:'Saya sudah menyalin',
   onConfirm:async()=>{pendingRecord={...request,action:'copy'};await record();}
  });
 };
 $('generateMarkdown').onclick=async()=>{
  if(loading||!selected.size||!basePrompt||!aiConfig.model||!aiConfig.configured||pendingRecord)return;
  const ids=[...selected],articles=ids.map(id=>state.articles.find(a=>a.id===id)).filter(Boolean);
  if(!articles.length){notice('Isu pilihan tidak ditemukan. Muat ulang daftar feed.','error');return;}
  if(articles.some(a=>a.selected_count)&&!confirm('Ada isu yang pernah dipilih. Lanjutkan untuk perkembangan baru?'))return;
  const metadata={edisi:$('promptEdition').value.trim()||null,tanggal:$('promptDate').value||null,isu:articles.map(a=>({judul:a.title,sumber:a.source,url:a.url,tanggal_publikasi:a.published,pernah_dipilih:!!a.selected_count}))};
  const prompt=window.CBAIGenerator.buildPrompt(basePrompt,metadata),request={ids,request_id:requestId(),action:'generate'};
  setLoading(true);const task=window.CBProgress.begin('Generate Markdown');task.update(10,'Menunggu respons Gemini (progres tahap, bukan waktu)');notice('Mengirim instruksi ke Google Gemini API. Menunggu dokumen Markdown selesai dibuat.');
  try{
   const generated=await window.CBAIGenerator.generateWithGemini({prompt,metadata,onProgress:progress=>{const count=progress.characters?` (${progress.characters.toLocaleString('id-ID')} karakter)`:'';notice((progress.status||'Gemini sedang bekerja...')+count);if(progress.characters)task.update(80,'Memvalidasi dokumen Markdown');}});
   const markdown=generated.markdown;
   const filename=generated.filename;
   task.update(90,'Menyiapkan unduhan');window.CBAIGenerator.downloadMarkdown(markdown,filename);task.success('Unduhan Markdown dimulai');
   pendingRecord=request;setLoading(false);notice(`Berkas ${filename} berhasil dibuat. Menyimpan riwayat pemilihan...`,'ok');await record();
  }catch(error){task.fail('Generate gagal: '+window.CBAIGenerator.formatError(error));setLoading(false);notice('Generate .md gagal: '+window.CBAIGenerator.formatError(error),'error');}
 };
 $('retryRecord').onclick=record;
})();
