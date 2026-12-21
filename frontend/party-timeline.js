import {api,escape} from './ui.js';

const castModes={Nefer:['skill','burst','performance'],Lauma:['skill','hold','burst'],Columbina:['skill','burst','cleanse'],Nahida:['skill','hold','burst'],Mualani:['skill','burst'],Mavuika:['skill','hold','burst','bike','ring'],Sandrone:['skill','burst','decoding'],Odette:['skill','burst','coda'],YaeMiko:['skill','burst']};
const label=value=>value.replaceAll('_',' ').replace(/^./,c=>c.toUpperCase()).replace('YaeMiko','Yae Miko');

export async function openPartyTimeline(){
  document.querySelector('#party-timeline-dialog')?.remove();
  const registry=await api('/api/rotations/party/catalog'),keys=Object.keys(registry.characters);
  const dialog=document.createElement('dialog');dialog.id='party-timeline-dialog';dialog.setAttribute('aria-label','Shared party timeline');
  dialog.innerHTML=`<div class="dialog-heading"><h2>Shared party timeline</h2><button class="icon-button" aria-label="Close shared party timeline">×</button></div>
  <p>Choose up to four characters. Enter casts, confirmed hit times and observed resource events. Damage uses server-owned talents and equipped builds. Missing application or timing research stays visibly unknown.</p>
  <p><strong>This is a supplied-contact reference. It does not automatically generate or certify complete rotations for these characters.</strong></p>
  <fieldset><legend>Party</legend>${keys.map(key=>`<label class="party-choice"><input type="checkbox" value="${key}" ${['Nefer','Lauma','Columbina','Nahida'].includes(key)?'checked':''}>${escape(label(key))}</label>`).join('')}</fieldset>
  <div class="stat-grid"><label>Build source<select class="party-source"><option value="owned">My equipped builds</option><option value="synthetic">Synthetic · level 90, C0, base talents 9</option></select></label><label>Initially active<select class="party-active"></select></label><label>Observe until (seconds)<input class="party-end" type="number" min="0" max="360" value="20"></label><label>Mavuika initial Fighting Spirit<input class="party-spirit" type="number" min="0" max="200" value="0"></label></div>
  <div class="party-energy stat-grid"></div><div class="party-events"></div><button class="party-add">Add confirmed event</button><button class="party-example">Load synthetic Lunar-Bloom example</button><button class="party-run">Calculate shared timeline</button><p class="party-status" role="status"></p><div class="party-result"></div>`;
  document.body.append(dialog);dialog.querySelector('.icon-button').onclick=()=>dialog.close();
  const selected=()=>[...dialog.querySelectorAll('.party-choice input:checked')].map(input=>input.value);
  const kinds={cast:'Cast / enter state',contact:'Confirmed hit',switch:'Switch active character',energy:'Confirmed flat energy',particle:'Particle pickup',collision:'Mualani collision',puffer:'Mualani Puffer pickup',nightsoul_burst:'Confirmed Nightsoul Burst',nightsoul_spend:'Additional confirmed Nightsoul consumption',seed_absorb:'Nefer seed absorption',dew:'Confirmed Verdant Dew gain',decoding_change:'Observed Decoding Power change',polestar:'Confirmed Polestar field / count',stellar_swirl:'Confirmed Stellar Swirl',lunar_bloom:'Confirmed Lunar-Bloom reaction',interference:'Confirmed Gravity Interference',exit:'Exit current state'};
  function refreshParty(){
    const party=selected();dialog.querySelector('.party-active').innerHTML=party.map(key=>`<option value="${key}">${escape(label(key))}</option>`).join('');
    dialog.querySelector('.party-energy').innerHTML=party.filter(key=>key!=='Mavuika').map(key=>`<label>${escape(label(key))} initial energy<input type="number" data-energy-key="${key}" min="0" max="200" value="0"></label>`).join('');
    dialog.querySelector('.party-events').innerHTML='';dialog.querySelector('.party-result').innerHTML='';dialog.querySelector('.party-status').textContent='Party changed. Enter confirmed events for this setup.';
  }
  dialog.querySelectorAll('.party-choice input').forEach(input=>input.onchange=()=>{if(selected().length>4){input.checked=false;dialog.querySelector('.party-status').textContent='Choose at most four party members.';return;}refreshParty();});
  function add(data={}){
    if(dialog.querySelectorAll('.party-event').length>=128)return;
    const party=selected();if(!party.length)return;
    const row=document.createElement('fieldset');row.className='party-event';
    row.innerHTML=`<div class="stat-grid"><label>Time (seconds)<input class="pt-time" type="number" min="0" max="360" step="any" value="${data.time??0}"></label><label>Character<select class="pt-actor">${party.map(key=>`<option>${key}</option>`).join('')}</select></label><label>Event<select class="pt-kind">${Object.entries(kinds).map(([key,text])=>`<option value="${key}">${escape(text)}</option>`).join('')}</select></label><label class="pt-ability-label">Ability<select class="pt-ability"></select></label><label class="pt-amount-label">Count / amount / confirmed field count<input class="pt-amount" type="number" min="-200" max="200" step="any" value="${data.amount??1}"></label><label class="pt-element-label">Pickup element<select class="pt-element">${['Clear','Pyro','Hydro','Cryo','Electro','Dendro','Anemo','Geo'].map(el=>`<option>${el}</option>`).join('')}</select></label><label>Targets (comma separated)<input class="pt-targets" value="enemy"></label><label class="pt-slot-label">Sakura slot<input class="pt-slot" type="number" min="1" max="3" value="1"></label><label class="pt-neighbors-label">Confirmed adjacent Sakura slots<input class="pt-neighbors" placeholder="e.g. 2,3; empty = no confirmed adjacency"></label></div><button class="pt-remove">Remove event</button>`;
    row.querySelector('.pt-actor').value=data.actor||party[0];row.querySelector('.pt-kind').value=data.kind||'cast';
    function update(){
      const actor=row.querySelector('.pt-actor').value,kind=row.querySelector('.pt-kind').value;
      const abilities=kind==='contact'?Object.keys(registry.characters[actor].attacks):kind==='interference'?['Lunar-Bloom','Lunar-Charged','Lunar-Crystallize']:castModes[actor];
      row.querySelector('.pt-ability').innerHTML=abilities.map(name=>`<option value="${name}">${escape(label(name))}</option>`).join('');
      row.querySelector('.pt-ability-label').hidden=!['cast','contact','interference'].includes(kind);
      row.querySelector('.pt-amount-label').hidden=!['energy','particle','nightsoul_spend','seed_absorb','dew','decoding_change','polestar'].includes(kind);
      row.querySelector('.pt-element-label').hidden=kind!=='particle';
      row.querySelector('.pt-slot-label').hidden=row.querySelector('.pt-neighbors-label').hidden=actor!=='YaeMiko';
    }
    row.querySelector('.pt-actor').onchange=update;row.querySelector('.pt-kind').onchange=update;row.querySelector('.pt-remove').onclick=()=>row.remove();dialog.querySelector('.party-events').append(row);update();if(data.ability)row.querySelector('.pt-ability').value=data.ability;
  }
  dialog.querySelector('.party-add').onclick=()=>add();refreshParty();
  dialog.querySelector('.party-example').onclick=()=>{
    dialog.querySelectorAll('.party-choice input').forEach(input=>input.checked=['Nefer','Lauma','Columbina','Nahida'].includes(input.value));refreshParty();dialog.querySelector('.party-source').value='synthetic';dialog.querySelector('.party-active').value='Lauma';
    [{actor:'Lauma',kind:'cast',ability:'skill',time:0},{actor:'Lauma',kind:'contact',ability:'skill',time:.5},{actor:'Columbina',kind:'switch',time:1},{actor:'Columbina',kind:'cast',ability:'skill',time:1.1},{actor:'Columbina',kind:'contact',ability:'skill',time:1.5},{actor:'Nefer',kind:'switch',time:3},{actor:'Nefer',kind:'cast',ability:'skill',time:3.1},{actor:'Nefer',kind:'cast',ability:'performance',time:4.1},...['phantasm1','shade1','shade2','phantasm2','shade3'].map((ability,i)=>({actor:'Nefer',kind:'contact',ability,time:4.2+i*.2}))].forEach(add);
    dialog.querySelector('.party-status').textContent='Synthetic example loaded. These illustrative contact times are assumptions, not a verified rotation. Calculate to inspect resource gates and remaining evidence gaps.';
  };
  dialog.querySelector('.party-run').onclick=async()=>{
    const status=dialog.querySelector('.party-status'),target=dialog.querySelector('.party-result'),button=dialog.querySelector('.party-run');button.disabled=true;
    try{
      const events=[...dialog.querySelectorAll('.party-event')].map(row=>{
        const kind=row.querySelector('.pt-kind').value,time=Number(row.querySelector('.pt-time').value),event={kind,actor:row.querySelector('.pt-actor').value,frame:Math.round(time*60),targets:row.querySelector('.pt-targets').value.split(',').map(t=>t.trim())};
        if(!Number.isFinite(time)||time<0)throw Error('Enter valid event times.');
        if(['cast','contact','interference'].includes(kind))event.ability=row.querySelector('.pt-ability').value;
        if(!row.querySelector('.pt-amount-label').hidden)event.amount=Number(row.querySelector('.pt-amount').value);
        if(kind==='particle')event.element=row.querySelector('.pt-element').value;
        if(event.actor==='YaeMiko'){event.slot=Number(row.querySelector('.pt-slot').value);const neighbors=row.querySelector('.pt-neighbors').value.trim();event.neighbors=neighbors?neighbors.split(',').map(n=>Number(n.trim())):[];}
        return event;
      });
      const result=await api('/api/rotations/party',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({team:selected(),events,initial_active:dialog.querySelector('.party-active').value,initial_energy:Object.fromEntries([...dialog.querySelectorAll('[data-energy-key]')].map(input=>[input.dataset.energyKey,Number(input.value)])),initial_fighting_spirit:Number(dialog.querySelector('.party-spirit').value),synthetic_reference:dialog.querySelector('.party-source').value==='synthetic',end_frame:Math.round(Number(dialog.querySelector('.party-end').value)*60)})});
      status.textContent=`${result.build_source}. ${result.total==null?'Complete total unavailable. Conditional known-hit subtotal: '+Math.round(result.known_damage).toLocaleString():events.length?'Supplied-contact damage: '+Math.round(result.total).toLocaleString():'No hits supplied.'}${result.rejected_events?' Some events were rejected.':''}`;
      target.innerHTML=`<p>Verdant Dew: ${result.verdant_dew} · Moonridge Dew: ${result.moonridge_dew} · Pale Hymn: ${result.pale_hymn}</p>${result.missing.length?`<details open><summary>Unresolved mechanics / inputs</summary><ul>${result.missing.map(m=>`<li>${escape(m)}</li>`).join('')}</ul></details>`:''}<div class="table-scroll"><table><thead><tr><th>Time</th><th>Character / hit</th><th>Damage type</th><th>Application / reaction</th><th>Damage</th></tr></thead><tbody>${result.events.map(hit=>`<tr><td>${hit.time.toFixed(3)}</td><td>${escape(label(hit.actor)+' · '+label(hit.ability))}</td><td>${escape(hit.pipeline)}</td><td>${hit.application===null?'Unknown':hit.application?'Yes':'No'} · ${escape(hit.reaction||'None established')}</td><td>${hit.damage==null?'Unknown':Math.round(hit.damage).toLocaleString()}</td></tr>`).join('')}</tbody></table></div><details><summary>Resource and action log</summary><ul>${result.log.map(e=>`<li>${e.time.toFixed(3)}s · ${escape(e.actor||'Party')} · ${escape(e.kind)} · ${escape(e.reason||e.ability||e.amount||'')}</li>`).join('')}</ul></details><details><summary>Full-kit work still outstanding</summary>${Object.entries(result.open_requirements).map(([key,items])=>`<h3>${escape(label(key))}</h3><ul>${items.map(item=>`<li>${escape(item)}</li>`).join('')}</ul>`).join('')}</details><p>${escape(result.classification)}</p>`;
    }catch(error){status.textContent=error.message;target.innerHTML='';}finally{button.disabled=false;}
  };
  dialog.showModal();
}
