let savedLibrary={},undoDraft=null,saveQueue=Promise.resolve(),saveTimer;
const clone=x=>JSON.parse(JSON.stringify(x));
function draft(){return {rows:clone(rows),settings:settings()};}
function persistDraft(){
 const data=draft();
 try{localStorage.setItem('clip-label-draft',JSON.stringify(data));}catch{$('libraryStatus').textContent='Browser storage is unavailable; download a CSV backup to keep your work.';}
 clearTimeout(saveTimer);saveTimer=setTimeout(()=>queueSave(data),400);
}
function queueSave(data){
 saveQueue=saveQueue.catch(()=>{}).then(()=>api('/library',{action:'draft',draft:data})).then(()=>{$('libraryStatus').textContent='Draft and preferences saved on this computer.';}).catch(e=>{$('libraryStatus').textContent='Draft not saved: '+e.message;});return saveQueue;
}
function applyDraft(d){
 if(!d||!Array.isArray(d.rows)||d.rows.some(r=>!product(r.product)))throw Error('This batch includes a filament no longer available in the catalog. Your current batch was kept.');
 if(d.rows.some(r=>r.spool_geometry&&!geometryNames[r.spool_geometry]))throw Error('This batch uses a spool geometry that is no longer available. Your current batch was kept.');
 if(d.rows.some(r=>!Number.isInteger(r.quantity)||r.quantity<1)||d.rows.reduce((n,r)=>n+r.quantity,0)>100)throw Error('Batch quantities must be whole numbers, with no more than 100 clips.');
 rows=clone(d.rows);if(rows.some(r=>r.spool_geometry))$('advanced').checked=true;
 $('holder_sleeve').value=d.settings?.holder_sleeve||'no';
 for(const k of ['printer','slicer','multicolor','font','type_size','vendor_size','color_size','style','holder_sleeve','nfc','tag_size','body_mode','text_mode']){
  if(d.settings?.[k]!==undefined){const el=$(k),v=String(d.settings[k]);if(el.tagName!=='SELECT'||[...el.options].some(o=>o.value===v))el.value=v;}
 }
 const dv=d.settings?.devices||{};for(const k of Object.keys(DEVICES))$('dev_'+k).value=dv[k]||0;updateDeviceSummary();updateNfcNote();
 renderRows();syncPrinter();
}
function rememberUndo(){undoDraft=draft();try{localStorage.setItem('clip-label-undo',JSON.stringify(undoDraft));}catch{}}
function renderLibrary(){
 const selected=$('savedBatch').value;
 $('savedBatch').innerHTML='<option value="">Choose a saved batch</option>'+Object.entries(savedLibrary).sort((a,b)=>a[1].name.localeCompare(b[1].name)).map(([k,v])=>`<option value="${esc(k)}">${esc(v.name)} · ${v.draft.rows.reduce((n,r)=>n+r.quantity,0)} clips</option>`).join('');
 $('savedBatch').value=selected;
}
$('saveBatch').onclick=()=>busy('Saving batch…',async()=>{
 clearTimeout(saveTimer);await saveQueue;
 const state=await api('/library',{action:'batch',name:$('batchName').value,draft:draft()});savedLibrary=state.batches;renderLibrary();$('savedBatch').value=$('batchName').value.trim().toLowerCase();$('libraryStatus').textContent='Named batch saved. Earlier versions are retained in the local library.';
});
$('loadBatch').onclick=()=>busy('Opening batch…',async()=>{
 const entry=savedLibrary[$('savedBatch').value];if(!entry)throw Error('Choose a saved batch first.');
 const before=draft();applyDraft(entry.draft);undoDraft=before;try{localStorage.setItem('clip-label-undo',JSON.stringify(before));}catch{}
 $('batchName').value=entry.name;invalidate();
});
$('newBatch').onclick=()=>{rememberUndo();rows=[];$('batchName').value='';$('savedBatch').value='';invalidate();renderRows();};
$('undoBatch').onclick=()=>busy('Restoring previous batch…',async()=>{
 let previous=undoDraft;try{previous=previous||JSON.parse(localStorage.getItem('clip-label-undo')||'null');}catch{}
 if(!previous)throw Error('There is no previous batch change to undo.');
 let current=draft();applyDraft(previous);undoDraft=current;try{localStorage.setItem('clip-label-undo',JSON.stringify(current));}catch{}invalidate();
});
function mergedRows(input){
 let result=[],map=new Map();
 for(const row of input){let key=JSON.stringify([row.product,row.swatch||product(row.product)?.swatch,row.spool_geometry||'']);if(map.has(key))map.get(key).quantity+=row.quantity;else{let copy=clone(row);map.set(key,copy);result.push(copy);}}
 if(result.some(r=>!Number.isInteger(r.quantity)||r.quantity<1)||result.reduce((n,r)=>n+r.quantity,0)>100)throw Error('Use whole quantities and no more than 100 clips per batch.');
 return result;
}
$('merge').onclick=()=>busy('Merging duplicates…',async()=>{let next=mergedRows(rows),count=rows.length-next.length;rememberUndo();rows=next;invalidate();renderRows();$('importReport').textContent=`Merged ${count} duplicate row${count===1?'':'s'}. Clip quantities are unchanged.`;});
function csvForRows(input){const quote=s=>'"'+String(s).replaceAll('"','""')+'"',geo=input.some(r=>r.spool_geometry);return '\uFEFF'+[['manufacturer','filament_type','color_name','quantity',...(geo?['spool_geometry']:[])],...input.map(r=>{let p=product(r.product);return [p.manufacturer,p.filament_type,p.color_name,r.quantity,...(geo?[r.spool_geometry?geometryName(r.spool_geometry):'']:[])];})].map(r=>r.map(quote).join(',')).join('\r\n')+'\r\n';}
$('exportCsv').onclick=()=>busy('Preparing CSV…',async()=>{
 if(!rows.length)throw Error('Add at least one label before downloading CSV.');mergedRows(rows);
 const url=URL.createObjectURL(new Blob([csvForRows(rows)],{type:'text/csv;charset=utf-8'}));let a=document.createElement('a');a.href=url;a.download=($('batchName').value.trim().replace(/[^\p{L}\p{N} _-]/gu,'-')||'Labels')+'.csv';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
});
async function importText(text){
 const mode=$('importMode').value,d=await api('/csv',{csv:text,mode,existing:rows});
 if(d.rows.length){let next=mergedRows(mode==='add'?[...rows,...d.rows]:d.rows);rememberUndo();rows=next;if(rows.some(r=>r.spool_geometry))$('advanced').checked=true;invalidate();renderRows();}
 $('importReport').innerHTML=`<p>${d.imported} CSV records imported (${d.total} clips ${mode==='add'?'added':'loaded'}). ${d.skipped.length} records skipped. Current batch: ${rows.reduce((n,r)=>n+r.quantity,0)} clips.${!d.rows.length?' Your existing batch was kept.':''}</p>`+(d.skipped.length?`<div class="scroll-table"><table><thead><tr><th>CSV row</th><th>Filament manufacturer</th><th>Type</th><th>Color / name</th><th>Quantity</th><th>Reason</th></tr></thead><tbody>${d.skipped.map(r=>`<tr><td>${r.row}</td><td>${esc(r.manufacturer)}</td><td>${esc(r.filament_type)}</td><td>${esc(r.color_name)}</td><td>${esc(r.quantity)}</td><td>${esc(r.reason)}</td></tr>`).join('')}</tbody></table></div><p class="small">${d.catalog_updated?`The catalog was last refreshed ${esc(d.catalog_updated)} and is checked against the manufacturers\' stores every day. `:''}Still missing after you fix typos? <a href="https://github.com/simpleenough77-fb/Filament-Clip-Studio-Web/issues/new?template=spool-request.yml" target="_blank" rel="noopener" style="color:#83b0ea">Ask for it to be added</a>.</p>`:'');
}
$('import').onclick=()=>$('file').click();$('file').onchange=()=>busy('Reading CSV…',async()=>{try{if($('file').files.length)await importText(await $('file').files[0].text());}finally{$('file').value='';}});
$('pasteRows').onclick=()=>{$('pastePanel').classList.remove('hidden');$('pasteText').focus();};
$('cancelPaste').onclick=()=>{$('pasteText').value='';$('pastePanel').classList.add('hidden');};
$('importPaste').onclick=()=>busy('Reading pasted rows…',async()=>{await importText(pastedTextToCsv($('pasteText').value));$('pasteText').value='';$('pastePanel').classList.add('hidden');});

let printerList=[],slicerList={};
const BRAND_SLICER={'Bambu Lab':'bambu_studio',Creality:'creality_print',Elegoo:'elegoo',Anycubic:'anycubic',Snapmaker:'snapmaker_orca',Prusa:'prusa'};
function currentPrinter(){return printerList.find(p=>p.id===$('printer').value)||printerList[0];}
function fillPrinters(){
 const defaultPrinter=printerList[0].id;const brands=sortAZ([...new Set(printerList.map(p=>p.brand))]);
 $('printer').innerHTML=brands.map(b=>`<optgroup label="${esc(b)}">${printerList.filter(p=>p.brand===b).sort((x,y)=>collator.compare(x.label,y.label)).map(p=>`<option value="${esc(p.id)}">${esc(p.label)}</option>`).join('')}</optgroup>`).join('');
 $('printer').value=defaultPrinter;
 $('slicer').innerHTML=Object.entries(slicerList).sort((x,y)=>collator.compare(x[1].label,y[1].label)).map(([id,s])=>`<option value="${esc(id)}">${esc(s.label)}</option>`).join('');
 $('slicer').value=BRAND_SLICER[currentPrinter().brand];syncPrinter();
}
function syncPrinter(){
 const p=currentPrinter();if(!p)return;
 $('multiLabel').classList.toggle('hidden',p.multi);
 if(p.multi)$('multicolor').value='yes';
 const single=!p.multi&&$('multicolor').value==='no';
 if(single)$('style').value='cut';
 [...$('style').options].forEach(o=>{o.disabled=single&&o.value!=='cut';});
 const s=$('slicer').value,sl=slicerList[s]||{},notes=[];
 if(single)notes.push('<strong>One filament at a time:</strong> labels are engraved into the clip body, so each plate prints in a single filament. The plate names say which filament each plate is for.');
 if(sl.family==='prusa')notes.push('<strong>PrusaSlicer:</strong> open the file as a project and keep the project settings. A batch with several plates downloads one project file per plate.');
 else if(sl.family==='orca'&&p.brand==='Bambu Lab')notes.push('<strong>'+esc(sl.label)+':</strong> the project uses a generic printer. Choose your own printer profile after opening it; the plate layout stays.');
 else if(sl.family==='orca')notes.push('<strong>'+esc(sl.label)+':</strong> open it as a project. The printer in the project is generic, so select your own printer profile after opening; the plate layout stays.');
 $('slicerNote').innerHTML=notes.join(' ');$('slicerNote').classList.toggle('hidden',!notes.length);
}
$('printer').addEventListener('change',()=>{const p=currentPrinter();$('slicer').value=BRAND_SLICER[p.brand];if(!p.multi)$('multicolor').value='no';syncPrinter();});
$('slicer').addEventListener('change',syncPrinter);$('multicolor').addEventListener('change',syncPrinter);

Promise.all([fetch('/catalog').then(r=>r.json()),fetch('/library').then(r=>r.json())]).then(([d,library])=>{
 catalog=d.products;geometryNames={};for(const p of catalog)geometryNames[p.spool_profile]??=p.manufacturer;try{$('advanced').checked=localStorage.getItem('clip-studio-advanced')==='1';}catch{}fonts=d.fonts;printerList=d.printers;slicerList=d.slicers;fillPrinters();$('font').innerHTML=options(sortAZ(fonts),fonts[0]);
 rows=[catalog.find(p=>p.color_name==='Blue'&&p.manufacturer==='Bambu Lab'),catalog.find(p=>p.color_name==='Dark Magic'&&p.filament_type==='PLA')].map(p=>({product:p.id,quantity:1,swatch:p.swatch}));
 let saved;try{saved=JSON.parse(localStorage.getItem('clip-label-draft')||'null');}catch{}
 saved=saved||library.draft||d.draft;
 if(saved)applyDraft(saved);else renderRows();
 savedLibrary=library.batches||{};renderLibrary();persistDraft();
}).catch(e=>$('error').textContent='Unable to load the catalog or saved batches: '+e.message);
