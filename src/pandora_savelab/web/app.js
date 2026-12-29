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
async function refresh(){const r=await api('library');state.saves=r.saves;if(!$('avatar').querySelector('img'))account(r.account);$('engineStatus').innerHTML=' <i></i> '+([r.engine?'BL1 configured':'BL1 unavailable',r.externalEngines?.bl2?'BL2 configured':'BL2 unavailable',r.externalEngines?.tps?'TPS configured':'TPS unavailable',r.externalEngines?.bl3?'BL3 configured':'BL3 unavailable'].join(' · '));$('engineStatus').classList.toggle('ready',r.engine);renderSaves()}
function renderSaves(){const list=$('saveList');list.replaceChildren();$('saveCount').textContent=state.saves.length;for(const s of state.saves){const b=el('button','save-card'+(state.selected===s.id?' selected':''));b.append(el('strong','',s.name),el('small','',s.source+' · '+Math.ceil(s.bytes/1024)+' KB'));b.onclick=()=>task(b,()=>openSave(s));list.append(b)}if(!state.saves.length)list.append(el('div','small','No imported saves yet.'))}
function navigate(cloud){show($('armoryPanel'),false);$('armoryNav').classList.remove('active');show($('recipePanel'),false);$('recipeNav').classList.remove('active');show($('cloudPanel'),cloud);show($('workspace'),!cloud);$('cloudNav').classList.toggle('active',cloud);$('libraryNav').classList.toggle('active',!cloud)}
const recipeLabels={'documented':'Documented hybrid','reference':'Weapon reference','edition-warning':'Edition warning','mod-only':'PC mod only'};
const gameNames={bl1:'Borderlands 1 / GOTY',bl2:'Borderlands 2',tps:'The Pre-Sequel',bl3:'Borderlands 3'};
const statLabels={damage:'Damage',accuracy:'Accuracy (%)',fireRate:'Fire rate',reloadTime:'Reload (s)',magazineSize:'Magazine'};
const rarities=['common','uncommon','rare','epic','legendary','pearlescent','seraph','effervescent'];
let recipes=[], recipeSelection=null;
function weaponCard(name,attributes,card,game){
 const model=card||{stats:{},illustration:'unknown',evidence:'native-fields-only'};
 const rarity=rarities.includes(model.rarity)?model.rarity:'unknown';
 const container=el('section','weapon-card rarity-'+rarity);
 const header=el('div','weapon-card-header');header.append(el('span','weapon-game',gameNames[game]||game),el('span','weapon-rarity',rarity==='unknown'?'Rarity unknown':rarity));
 container.append(header,el('h3','weapon-name',name));
 const art=el('div','weapon-art');
 if(model.illustration==='weapon'){const silhouette=el('div','generic-weapon');silhouette.setAttribute('aria-hidden','true');art.append(silhouette,el('span','illustration-label','Generic illustration'))}
 else {art.append(el('span','generic-equipment',model.illustration==='equipment'?'◈':'◇'),el('span','illustration-label',model.illustration==='unknown'?'No verified weapon image':'Generic equipment'))}
 container.append(art);
 const meta=el('div','weapon-meta');
 meta.append(el('span','',model.weaponType||'Type unverified'),el('span','',attributes.level==null?'Level —':'Level '+display(attributes.level)));
 container.append(meta);
 const stats=el('div','weapon-stats');for(const [key,label] of Object.entries(statLabels)){
  const line=el('div','weapon-stat');line.append(el('span','',label),el('strong','',display(model.stats?.[key])));stats.append(line)
 }container.append(stats);
 const extra=el('div','weapon-extra');
 for(const [key,label] of [['manufacturer','Manufacturer'],['opLevel','OP requirement'],['mayhemLevel','Mayhem level'],['anointment','Anointment']])if(attributes[key]!=null){const line=el('div','weapon-stat');line.append(el('span','',label),el('strong','',display(attributes[key])));extra.append(line)}
 if(extra.children.length)container.append(extra);
 if(model.effectSummary||model.nativeRedTexts?.length){
  const special=el('div','weapon-special');
  special.append(el('strong','','Special effect / research'));
  const bundles=model.redText?[model.redText]:(model.nativeRedTexts||[]);
  if(bundles.length){
   for(const bundle of bundles){
   for(const line of bundle.lines){
    const row=el('div','red-card-line');row.append(el('span','',line.text));
    if(line.part)row.append(el('small','',line.part));
    special.append(row)
   }
   special.append(el('small','', 'Local text · '+bundle.edition+' · '+bundle.locale+' · '+bundle.source+' · not verified in-game'))
   }
  }else special.append(el('small','','Original red text: see reference links or add private local text.'));
  if(model.effectSummary)special.append(el('p','',model.effectSummary));
  for(const detail of model.effectDetails||[]){
   const row=el('div','effect-detail');row.append(el('strong','',detail.part),el('span','',detail.effect));
   const a=el('a','','Source');a.href=detail.source;a.target='_blank';a.rel='noopener noreferrer';row.append(a);special.append(row)
  }
  container.append(special)
 }
 const evidence=model.evidence==='synthetic'?'Synthetic stats · not game calculations':model.evidence==='reference-only'?'Reference only · exact stats unavailable':'Only observed native fields · unavailable stats shown as —';
 container.append(el('p','card-evidence',evidence));return container
}
function renderRecipes(){
 const query=$('recipeSearch').value.toLowerCase(),filter=$('recipeFilter').value,game=$('recipeGame').value,box=$('recipeList');box.replaceChildren();
 const visible=recipes.filter(r=>r.game===game&&(filter==='all'||r.status===filter)&&[r.name,r.base,r.donor,r.slot,r.effect,...(r.card?.effectDetails||[]).flatMap(d=>[d.part,d.effect]),...(r.card?.redText?.lines||[]).map(l=>l.text)].join(' ').toLowerCase().includes(query));
 if(!visible.some(r=>r.id===recipeSelection))recipeSelection=visible[0]?.id||null;
 $('recipeCount').textContent=visible.length+' weapon references';
 for(const r of visible){const button=el('button','recipe-row'+(r.id===recipeSelection?' selected':''));
  button.append(el('strong','',r.name),el('span','small',recipeLabels[r.status]+' · '+(r.weaponType||'Type unverified')));
  button.onclick=()=>{recipeSelection=r.id;renderRecipes()};box.append(button)}
 if(!visible.length)box.append(el('p','no-results','No matching weapons.'));
 renderRecipeDetail(visible.find(r=>r.id===recipeSelection))
}
function renderRecipeDetail(r){
 const box=$('recipeDetail');box.replaceChildren();
 if(!r){box.append(el('p','no-results','Select a weapon.'));return}
 const matching=state.data?.game.id===r.game, preview=matching&&state.example, parsed=matching&&!state.example&&state.data?.documentKind==='character'&&state.selected;
 const usable=['documented','reference'].includes(r.status);
 const level=el('input');level.type='number';level.min='1';level.max='32767';level.value=matching&&Number.isInteger(state.data.character.level)&&state.data.character.level>0?state.data.character.level:1;
 const card=weaponCard(r.name,{level:null},r.card,r.game);box.append(card);
 if(r.donor)box.append(el('p','small',r.base+' + '+r.donor+' · '+r.slot));
 const links=el('div','recipe-links');for(const [i,url] of r.sources.entries()){const a=el('a','',r.sources.length===1?'Source':'Source '+(i+1));a.href=url;a.target='_blank';a.rel='noopener noreferrer';links.append(a)}box.append(links)
 const label=el('label','recipe-level','Desired level');label.append(level);box.append(label);
 const add=el('button','button primary',preview?'Add to sample inventory':'Save addition plan');add.disabled=!(usable&&(preview||parsed));
 add.onclick=()=>task(add,async()=>{
  if(!level.checkValidity()||level.value==='')throw Error('Choose a positive desired level.');
  const n=Number(level.value);
  if(preview){
   const list=state.data.containers.weapons;list.push({name:r.name,ref:{document:'character',container:'weapons',nativeIndex:list.length},parts:[],attributes:{level:n},card:r.card});
   state.kind='weapons';state.index=list.length-1;navigate(false);renderData();notice('Added to synthetic sample only. No save file was changed.');
  }else{
   await api('recipe-plan',{id:state.selected,format:state.format,recipeId:r.id,level:n});
   notice('Unresolved addition plan saved locally. No new weapon or edited save file was generated.');
  }
 });
 const keep=el('button','button secondary','Save reference to My Armory');
 keep.onclick=()=>task(keep,async()=>{await api('armory/entries',{game:r.game,title:r.name,state:'reference',recipeId:r.id,category:r.weaponType||'',provenance:'Pandora recipe catalog'});notice('Reference saved to your private Armory. No save changed.')});
 box.append(keep);
 box.append(add,el('p','small',!usable?'Edition-warning and PC-mod references cannot be planned.':preview?'Demonstration only: sample inventory resets when switching games.':parsed?'Plan only. Native item IDs and insertion are not verified.':'Open a matching character save or game preview to continue.'));
}
async function openRecipes(){
 const r=await api('recipes');recipes=r.entries;if(r.textWarning)notice(r.textWarning,true);
 if(state.data?.game.id)$('recipeGame').value=state.data.game.id;
 $('recipeContext').textContent=state.data?(state.example?'Sample mode · '+gameNames[state.data.game.id]+' · no file changes.':'Selected save · '+gameNames[state.data.game.id]+' · additions are unresolved plans only.'):'Catalog only · open a character or sample to plan an addition.';
 show($('armoryPanel'),false);$('armoryNav').classList.remove('active');show($('recipePanel'),true);show($('workspace'),false);show($('cloudPanel'),false);$('recipeNav').classList.add('active');$('libraryNav').classList.remove('active');$('cloudNav').classList.remove('active');renderRecipes()
}
$('recipeNav').onclick=()=>task($('refresh'),openRecipes);
$('addWeapon').onclick=()=>task($('refresh'),openRecipes);
$('recipeSearch').oninput=renderRecipes;$('recipeFilter').onchange=renderRecipes;$('recipeGame').onchange=renderRecipes;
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
 panel.append(weaponCard(item.name,item.attributes,item.card,d.game.id));
 const details=el('details','part-details');details.append(el('summary','','Part references ('+item.parts.length+')'));
 const parts=el('div','parts');for(const p of item.parts){const row=el('div','part');row.append(el('span','',p.label),el('span','',p.reference??'—'));parts.append(row)}details.append(parts);panel.append(details,el('p','','Properties'));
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
let armoryEntries=[], armorySelection=null;
async function loadArmory(){armoryEntries=(await api('armory')).entries;renderArmory()}
async function openArmory(){navigate(false);show($('workspace'),false);show($('armoryPanel'),true);$('libraryNav').classList.remove('active');$('armoryNav').classList.add('active');$('crumb').textContent='My Armory';await loadArmory()}
function armoryField(parent,label,name,value='',multiline=false){
 const l=el('label','armory-field',label),input=el(multiline?'textarea':'input');input.name=name;input.value=value;l.append(input);parent.append(l);return input
}
function renderArmory(){
 const box=$('armoryList');box.replaceChildren();const q=$('armorySearch').value.toLowerCase(),game=$('armoryGame').value;
 const add=el('button','recipe-row','＋ Store an opaque code');add.onclick=()=>{armorySelection=null;renderArmory()};box.append(add);
 const visible=armoryEntries.filter(e=>(!game||e.game===game)&&(!$('armoryFavorites').checked||e.favorite)&&[e.title,e.notes,e.provenance,...e.tags].join(' ').toLowerCase().includes(q));
 for(const e of visible){const b=el('button','recipe-row'+(e.id===armorySelection?' selected':''));b.append(el('strong','',(e.favorite?'★ ':'')+e.title),el('span','small',gameNames[e.game]+' · '+e.state));b.onclick=()=>{armorySelection=e.id;renderArmory()};box.append(b)}
 const e=armoryEntries.find(e=>e.id===armorySelection);const detail=$('armoryDetail');detail.replaceChildren();detail.append(el('h2','',e?'Edit Armory entry':'Store an opaque code'));
 const form=el('div','armory-form');detail.append(form);
 let gameInput,code;
 if(!e){const label=el('label','armory-field','Game');gameInput=el('select');for(const [id,name] of Object.entries(gameNames)){const opt=el('option','',name);opt.value=id;gameInput.append(opt)}gameInput.value=game||'bl1';label.append(gameInput);form.append(label)}
 else{form.append(el('p','small',gameNames[e.game]+' · '+e.state));if(e.recipeId)form.append(el('p','small','Catalog reference: '+e.recipeId))}
 const name=armoryField(form,'Title','title',e?.title||'');
 if(!e||e.code!==null){code=armoryField(form,'Opaque code (unverified)','code',e?.code||'',true);if(e)code.readOnly=true}
 const notes=armoryField(form,'Notes','notes',e?.notes||'',true),tags=armoryField(form,'Tags (comma separated)','tags',e?.tags.join(', ')||'');
 const category=armoryField(form,'Category (optional)','category',e?.category||''),rarity=armoryField(form,'Rarity (optional, self-described)','rarity',e?.rarity||'');
 const favLabel=el('label','','Favorite'),fav=el('input');fav.type='checkbox';fav.checked=e?.favorite||false;favLabel.prepend(fav);form.append(favLabel);
 const save=el('button','button primary',e?'Save changes':'Store code');detail.append(save);
 save.onclick=()=>task(save,async()=>{const fields={title:name.value,notes:notes.value,tags:tags.value.split(',').map(t=>t.trim()).filter(Boolean),category:category.value,rarity:rarity.value,favorite:fav.checked};
 const saved=e?await api('armory/update',{id:e.id,changes:fields}):await api('armory/entries',{...fields,game:gameInput.value,state:'opaque-unverified',code:code.value,provenance:'User supplied'});armorySelection=saved.id;await loadArmory();notice('Saved to private Armory.')});
 if(e){const del=el('button','button secondary','Delete entry');del.onclick=()=>task(del,async()=>{if(!confirm('Delete this Armory entry? Your savegames are not affected.'))return;await api('armory/delete',{id:e.id,confirm:true});armorySelection=null;await loadArmory()});detail.append(del)}
 if(e?.game==='bl1'&&e.state==='opaque-unverified'){
  const checkBox=el('div','armory-form');checkBox.append(el('h3','','Check BL1 text code'));
  const fmt=el('select');for(const [id,name] of [['','Select text layout'],['willowtree-bl1-text-v4','Four numeric values'],['willowtree-bl1-text-v6','Six numeric values']]){const opt=el('option','',name);opt.value=id;fmt.append(opt)}fmt.setAttribute('aria-label','Code layout');
  const kind=el('select');for(const [id,name] of [['','Select item kind'],['weapon','Weapon (14 parts)'],['item','Other item (9 parts)']]){const opt=el('option','',name);opt.value=id;kind.append(opt)}kind.setAttribute('aria-label','Item kind');
  checkBox.append(fmt,kind);const edition=armoryField(checkBox,'Exact local catalog edition label (optional)','edition',e.edition||'');
  const check=el('button','button secondary','Check code and references'),result=el('div');checkBox.append(check,result);detail.append(checkBox);
  check.onclick=()=>task(check,async()=>{result.replaceChildren();if(!fmt.value||!kind.value)throw Error('Select the known text layout and item kind.');
   const r=await api('gear/check',{game:'bl1',format:fmt.value,kind:kind.value,code:e.code,edition:edition.value});
   result.append(el('strong','','Text decoded · native compatibility unknown'));
   for(const [status,n] of Object.entries(r.referenceCounts))result.append(el('p','small',n+' · '+status));
   const parts=el('details');parts.append(el('summary','','Ordered part references'));for(const s of r.slots)parts.append(el('p','small',(s.index+1)+'. '+(s.reference||'(empty)')+' · '+s.status));result.append(parts);
   const canonical=armoryField(result,'Canonical code (copy manually)','canonical',r.candidate.canonicalCode,true);canonical.readOnly=true;
   result.append(el('p','small','No slot, level, DLC or build validation. No insertion or save changes.'));
  });
 }
 detail.append(el('p','small','Native insertion is not enabled. User-provided metadata is not verified game data.'))
}
$('armoryNav').onclick=()=>task($('refresh'),openArmory);
$('armorySearch').oninput=renderArmory;$('armoryGame').onchange=renderArmory;$('armoryFavorites').onchange=renderArmory;
$('armoryExport').onclick=()=>task($('armoryExport'),async()=>{const data=await api('armory/export');const url=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:'application/json'}));const a=el('a');a.href=url;a.download='pandora-armory.private.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);notice('Private export prepared. Keep it out of public repositories.')});
$('armoryImport').onchange=()=>task($('refresh'),async()=>{const f=$('armoryImport').files[0];if(!f)return;$('armoryImport').value='';const box=$('armoryImportPreview');box.replaceChildren();show(box,false);if(f.size>4*1024*1024)throw Error('Collection exceeds 4 MiB.');const bundle=JSON.parse(await f.text());const preview=await api('armory/import',{bundle,confirm:false});box.append(el('h3','','Import preview: '+preview.count+' entries'),el('p','small','Duplicates stay separate. No entry is verified by importing it.'));for(const e of preview.entries)box.append(el('p','small',gameNames[e.game]+' · '+e.title));const apply=el('button','button primary','Confirm import'),cancel=el('button','button secondary','Cancel');box.append(apply,cancel);show(box,true);cancel.onclick=()=>{box.replaceChildren();show(box,false)};apply.onclick=()=>task(apply,async()=>{await api('armory/import',{bundle,confirm:true});box.replaceChildren();show(box,false);await loadArmory();notice('Collection imported. No saves changed.')})});
refresh().catch(e=>notice(e.message,true));
