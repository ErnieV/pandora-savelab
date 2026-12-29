'use strict';
const $=id=>document.getElementById(id);
const token=document.querySelector('meta[name=pandora-token]').content;
const state={saves:[],selected:null,data:null,kind:'weapons',index:null,example:false,busy:false,catalog:null,format:'auto'};
const el=(tag,cls,text)=>{const n=document.createElement(tag);if(cls)n.className=cls;if(text!==undefined)n.textContent=String(text);return n};
const show=(n,visible)=>n.classList.toggle('hidden',!visible);
const format=n=>Number.isFinite(n)?n.toLocaleString('en-US'):'—';
function notice(text,error=false){$('message').textContent=text;$('message').classList.toggle('error',error);show($('message'),!!text)}
async function api(path,body,raw=false){
 const init={headers:{'X-Pandora-Token':token}};
 if(body!==undefined){init.method='POST';if(raw){init.headers['X-File-Name']=body.name.replace(/[^\x20-\x7e]/g,'_');init.body=body}else{init.headers['Content-Type']='application/json';init.body=JSON.stringify(body)}}
 const res=await fetch('/api/'+path,init),data=await res.json();if(!res.ok)throw Error(data.error||'Request failed');return data
}
async function task(button,fn){if(state.busy)return;state.busy=true;const original=button.textContent;button.disabled=true;button.textContent='Working…';notice('');try{await fn()}catch(e){notice(e.message,true)}finally{button.disabled=false;button.textContent=original;state.busy=false}}
function account(a){$('gamertag').textContent=a.gamertag||'Local account';$('accountStatus').textContent=a.state==='connected'?'Xbox session available':a.state==='expired'?'Sign-in expired':'Offline workspace';$('avatar').replaceChildren();if(a.avatar){const image=el('img');image.alt='Xbox gamerpic';image.referrerPolicy='no-referrer';image.src=a.avatar;image.addEventListener('error',()=>{$('avatar').replaceChildren('X')});$('avatar').append(image)}else $('avatar').textContent=(a.gamertag||'X').slice(0,1).toUpperCase()}
async function refresh(){const r=await api('library');state.saves=r.saves;if(!$('avatar').querySelector('img'))account(r.account);$('engineStatus').innerHTML=' <i></i> '+([r.engine?'BL1 configured':'BL1 unavailable',r.externalEngines?.bl2?'BL2 configured':'BL2 unavailable',r.externalEngines?.bl3?'BL3 configured':'BL3 unavailable'].join(' · '));$('engineStatus').classList.toggle('ready',r.engine);renderSaves()}
function renderSaves(){const list=$('saveList');list.replaceChildren();$('saveCount').textContent=state.saves.length;for(const s of state.saves){const b=el('button','save-card'+(state.selected===s.id?' selected':''));b.append(el('strong','',s.name),el('small','',s.source+' · '+Math.ceil(s.bytes/1024)+' KB'));b.onclick=()=>task(b,()=>openSave(s));list.append(b)}if(!state.saves.length)list.append(el('div','small','No imported saves yet.'))}
function navigate(cloud){show($('recipePanel'),false);$('recipeNav').classList.remove('active');show($('cloudPanel'),cloud);show($('workspace'),!cloud);$('cloudNav').classList.toggle('active',cloud);$('libraryNav').classList.toggle('active',!cloud)}
const recipeLabels={'documented':'Documented hybrid','reference':'God-roll reference','edition-warning':'Edition warning','mod-only':'PC mod only'};
let recipes=[];
function renderRecipes(){
 const query=$('recipeSearch').value.toLowerCase(),filter=$('recipeFilter').value,box=$('recipeList');box.replaceChildren();
 const visible=recipes.filter(r=>(filter==='all'||r.status===filter)&&[r.name,r.base,r.donor,r.slot,r.effect].join(' ').toLowerCase().includes(query));
 $('recipeCount').textContent=visible.length+' references';
 for(const r of visible){
  const card=el('article','panel recipe-card');card.append(el('span','recipe-tag '+r.status,recipeLabels[r.status]),el('h2','',r.name),el('p','recipe-parts',r.donor?r.base+' + '+r.donor+' · '+r.slot:r.base),el('p','',r.effect),el('p','small','Series S: unverified'));
  const links=el('div','recipe-links');for(const [i,url] of r.sources.entries()){const a=el('a','',r.sources.length===1?'Source':'Source '+(i+1));a.href=url;a.target='_blank';a.rel='noopener noreferrer';links.append(a)}card.append(links);box.append(card);
 }
 if(!visible.length)box.append(el('p','no-results','No matching recipes.'));
}
$('recipeNav').onclick=()=>task($('refresh'),async()=>{const r=await api('recipes');recipes=r.entries;show($('recipePanel'),true);show($('workspace'),false);show($('cloudPanel'),false);$('recipeNav').classList.add('active');$('libraryNav').classList.remove('active');$('cloudNav').classList.remove('active');renderRecipes()});
$('recipeSearch').oninput=renderRecipes;$('recipeFilter').onchange=renderRecipes;
async function openSave(s,format='auto'){
 const r=await api('inspect',{id:s.id,format});state.format=format;state.selected=s.id;state.example=false;state.data=r.view;state.kind=r.view?.game.containers[0]||'weapons';state.index=null;show($('empty'),false);show($('previewSelector'),false);show($('formatSelector'),true);show($('nativeInspect'),true);$('nativeFormat').value=format;navigate(false);renderSaves();
 $('crumb').textContent=s.name;$('source').textContent=r.view?r.view.game.label+' · '+s.source:s.source;
 $('character').textContent=r.view?.character?.name||s.name;
 $('subtitle').textContent=r.view?(r.view.character.class||'Character')+' · '+r.view.game.state:r.info.signature_hint;
 $('saveStatus').textContent=r.verifiedBackup?'Backup verified':'Local original';show($('roundtrip'),!!r.view?.game.capabilities.roundtrip);
 renderData();if(r.note)notice(r.note,true)
}
const display=v=>v===null||v===undefined?'—':typeof v==='number'?format(v):String(v);
const containerNames={inventory:'Inventory',weapons:'Weapons',items:'Items',bank:'Bank',sharedBank:'Shared bank',lostLoot:'Lost loot'};
function renderData(){
 const d=state.data;show($('metrics'),!!d&&d.documentKind!=='profile');show($('detail'),!!d);show($('gameProperties'),!!d);if(!d)return;
 const c=d.character||{};for(const key of ['level','cash','experience'])$(key).textContent=format(c[key]);$('backpack').textContent=format(c.backpackSize);
 const props=$('gameProperties');props.replaceChildren();
 for(const f of d.game.characterFields){if(c[f.key]!==undefined&&c[f.key]!==null){const chip=el('div','property-chip');chip.append(el('span','',f.label),el('strong','',display(c[f.key])));props.append(chip)}}
 show(props,!!props.children.length);
 const tabs=$('inventoryTabs');tabs.replaceChildren();
 for(const k of d.game.containers){const b=el('button',k===state.kind?'active':'',containerNames[k]);b.dataset.kind=k;b.setAttribute('role','tab');b.setAttribute('aria-selected',String(k===state.kind));b.append(el('span','',(d.containers[k]||[]).length));b.onclick=()=>{state.kind=k;state.index=null;renderItems();renderInspector()};tabs.append(b)}
 const secondary=d.game.itemFields.find(f=>f.key===d.game.secondaryColumn);$('secondaryColumn').textContent=secondary?.label||'—';
 $('inspectorMode').textContent=d.game.capabilities.draft?'DRAFT':'READ ONLY';$('search').value='';renderItems();renderInspector();
}
function renderItems(){
 const d=state.data;if(!d)return;const all=d.containers[state.kind]||[],query=$('search').value.toLowerCase(),list=$('items');list.replaceChildren();
 document.querySelectorAll('.tabs button').forEach(b=>{b.classList.toggle('active',b.dataset.kind===state.kind);b.setAttribute('aria-selected',String(b.dataset.kind===state.kind))});
 $('inventoryCount').textContent=all.length+' records · '+(all[0]?.ref.document==='profile'?'Profile document':'Character document');
 for(let i=0;i<all.length;i++){const item=all[i],a=item.attributes;
  if(query&&!([item.name,...item.parts.map(p=>p.reference),...Object.values(a)].join(' ').toLowerCase().includes(query)))continue;
  const row=el('button','item-row'+(i===state.index?' selected':''));const cell=el('div');const title=el('strong','',item.name);
  title.prepend(el('span','item-icon',state.kind==='weapons'?'✦':'◈'));cell.append(title,el('small','',item.parts.length+' parts · '+(state.example?'Synthetic example':'Native record '+(item.ref.nativeIndex+1))));
  row.append(cell,el('span','',display(a.level)),el('span','',display(a[d.game.secondaryColumn])));row.onclick=()=>{state.index=i;renderItems();renderInspector()};list.append(row)
 }
 if(!list.children.length)list.append(el('div','no-results','No matching records.'));
}
function renderInspector(){
 const panel=$('itemDetail');panel.replaceChildren();const d=state.data,item=d?.containers[state.kind]?.[state.index];
 if(!item){panel.className='inspector-empty';panel.textContent='Select an inventory item to inspect its fields and components.';$('itemSubtitle').textContent='Select an inventory item';return}
 panel.className='item-body';$('itemSubtitle').textContent=(item.ref.document==='profile'?'Profile':'Character')+' · record '+(item.ref.nativeIndex+1);
 const title=el('div','item-title');title.append(el('span','item-icon','◈'),el('strong','',item.name));panel.append(title,el('p','','Part references'));
 const parts=el('div','parts');for(const p of item.parts){const row=el('div','part');row.append(el('span','',p.label),el('span','',p.reference??'—'));parts.append(row)}panel.append(parts,el('p','','Properties'));
 const fields=el('div','fields'),inputs={};
 for(const f of d.game.itemFields){const label=el('label','',f.label),value=item.attributes[f.key];
  if(f.mode==='draft'&&d.game.capabilities.draft&&Number.isInteger(value)){const input=el('input');input.type='number';input.min=String(f.min);input.max=String(f.max);input.value=value;inputs[f.key]=input;label.append(input)}
  else{label.append(el('strong','field-value',display(value)))}
  fields.append(label)
 }panel.append(fields);
 if(Object.keys(inputs).length){const save=el('button','button primary','Save edit plan');save.onclick=()=>task(save,async()=>{if(!Object.values(inputs).every(input=>input.checkValidity()&&input.value!==''))throw Error('Use valid nonnegative values.');const proposed=Object.fromEntries(Object.entries(inputs).map(([k,input])=>[k,Number(input.value)]));await api('draft',{id:state.selected,kind:item.ref.container,index:item.ref.nativeIndex,fields:proposed});notice('Draft saved locally. Original save unchanged. No modified save or cloud upload was generated.')});panel.append(save)}
 panel.append(el('p','small',d.preview?'Synthetic preview. No game parser or write operation is used.':d.game.capabilities.draft?'Draft only. Raw format fields are not validated game stats.':'Read-only native record. Unknown or packed parts are not guessed.'));
}
async function demo(game='bl1'){
 if(typeof game!=='string')game='bl1';
 await task($('refresh'),async()=>{
  if(!state.catalog){state.catalog=await api('editor-catalog');const selector=$('previewGame');selector.replaceChildren();for(const g of state.catalog.games){const o=el('option','',g.label);o.value=g.id;selector.append(o)}}
  const view=await api('preview',{game});navigate(false);state.selected=null;state.example=true;state.kind='weapons';state.index=0;state.data=view;
  $('previewGame').value=game;show($('previewSelector'),true);show($('formatSelector'),false);show($('nativeInspect'),false);$('source').textContent=view.game.label+' · SYNTHETIC PREVIEW';$('character').textContent=view.character.name;
  $('subtitle').textContent=view.game.engine+' · '+view.game.state;$('saveStatus').textContent='Demo · no real save';$('crumb').textContent='Game preview';show($('empty'),false);show($('roundtrip'),false);renderSaves();renderData();notice('')
 })
}
$('previewGame').onchange=()=>demo($('previewGame').value);
$('refresh').onclick=()=>task($('refresh'),refresh);
$('profile').onclick=()=>task($('profile'),async()=>{const p=await api('profile',{});account(p);if(p.note)notice(p.note)});
$('libraryNav').onclick=()=>navigate(false);$('cloudNav').onclick=()=>navigate(true);
$('importFile').onchange=()=>{const f=$('importFile').files[0];if(!f)return;task($('refresh'),async()=>{const r=await api('import',f,true);await refresh();await openSave(state.saves.find(s=>s.id===r.id));$('importFile').value=''})};
$('discover').onclick=()=>task($('discover'),async()=>{const games=await api('titles',{});const box=$('titles');box.replaceChildren();if(!games.length)box.append(el('p','callout','No Borderlands titles found.'));for(const g of games){const row=el('div','game-row'),desc=el('div');desc.append(el('strong','',g.name),el('p','',g.devices.join(' · ')||'Platform not confirmed'));const b=el('button','button secondary',g.available?'Download backup':'Unavailable');b.disabled=!g.available;b.onclick=()=>task(b,async()=>{const r=await api('export',{id:g.id});await refresh();navigate(false);notice('Cloud export status: '+r.status+'. Choose a downloaded payload in the library.')});row.append(desc,b);box.append(row)}});
$('nativeInspect').onclick=()=>task($('nativeInspect'),()=>openSave(state.saves.find(s=>s.id===state.selected),$('nativeFormat').value));
$('roundtrip').onclick=()=>task($('roundtrip'),async()=>{const r=await api('roundtrip',{id:state.selected,format:state.format});notice(r.parsed?(r.parsed.identical?'Roundtrip is byte-identical. No output was retained.':'Roundtrip differs. Do not edit or restore this save.'):(r.note||'No result.'),!r.parsed?.identical)});
$('demo').onclick=demo;$('emptyDemo').onclick=demo;
$('search').oninput=renderItems;
refresh().catch(e=>notice(e.message,true));
