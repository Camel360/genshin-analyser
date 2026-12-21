import {api,escape} from './ui.js';

export function openXianglingLab(keys=['Xiangling']) {
  document.querySelector('#xiangling-dialog')?.remove();
  const dialog=document.createElement('dialog');dialog.id='xiangling-dialog';
  dialog.innerHTML=`<div class="dialog-heading"><h2>Xiangling rotation timeline</h2><button class="icon-button" aria-label="Close Xiangling timeline">×</button></div>
    <p>Guoba and Pyronado apply Pyro on every contact. The three opening swings share standard ICD. Inspect damage, snapshot captures, aura changes and burst readiness on one clock.</p>
    <label>Build source<select class="xl-source"><option value="owned">My equipped Xiangling</option><option value="synthetic">Synthetic reference · base talents 9</option></select></label>
    <p>Start with Guoba → Burst. Contact times below are explicit stationary reference assumptions, not guaranteed hits. Snapshot timing is approximately 46 frames after burst cast; exact boundary timing is uncertain.</p>
    <div class="stat-grid"><label>Initial energy<input class="xl-energy" type="number" min="0" max="80" value="80"></label><label>Observe until (seconds)<input class="xl-end" type="number" min="1" max="360" value="20"></label></div>
    <fieldset><legend>Confirmed support window</legend><p>Select an available party effect, then enter its observed window. Magnitudes come from the equipped build. No effect is assumed active.</p><label>Effect<select class="xl-effect"><option value="">No confirmed support effect</option></select></label><div class="stat-grid"><label>Starts (seconds)<input class="xl-buff-start" type="number" min="0" max="360" value="0"></label><label>Ends (seconds)<input class="xl-buff-end" type="number" min="0" max="360" value="12"></label></div></fieldset><div class="xl-actions"></div><button class="xl-add">Add action</button><button class="xl-run">Calculate Xiangling timeline</button>
    <p class="xl-status" role="status"></p><div class="xl-result"></div>`;
  document.body.append(dialog);dialog.querySelector('.icon-button').onclick=()=>dialog.close();
  function add(kind='burst',time=0) {
    if(dialog.querySelectorAll('.xl-row').length>=64)return;
    const row=document.createElement('fieldset');row.className='xl-row';
    row.innerHTML=`<div class="stat-grid"><label>Time (seconds)<input class="xl-time" type="number" min="0" max="360" step="0.0166666667" value="${time}"></label><label>Action<select class="xl-kind">${[['skill','Guoba'],['burst','Pyronado'],['normal','Confirmed normal attack'],['charged','Charged attack'],['plunge_low','Low plunge contact'],['plunge_high','High plunge contact'],['pepper_pickup','Pick up Guoba pepper'],['energy','Confirmed flat energy'],['application','Confirmed elemental application']].map(([k,v])=>`<option value="${k}">${v}</option>`).join('')}</select></label><label class="xl-actor-label">Application source<select class="xl-actor"></select></label><label class="xl-element-label">Element<select class="xl-element">${['Hydro','Cryo','Electro','Pyro','Dendro','Anemo','Geo'].map(e=>`<option>${e}</option>`).join('')}</select></label><label class="xl-gauge-label">Gauge (units)<input class="xl-gauge" type="number" min="0.1" max="8" step="0.1" value="1"></label><label class="xl-contact-label">Contact times (seconds, comma separated)<input class="xl-contacts" placeholder="Empty = nominal reference; none = no hits"></label><label class="xl-normal-label">Normal index<input class="xl-normal" type="number" min="1" max="5" value="1"></label><label class="xl-amount-label">Energy<input class="xl-amount" type="number" min="0" max="200" value="80"></label></div><button class="xl-remove">Remove action</button>`;
    row.querySelector('.xl-kind').value=kind;
    const sourceKeys=()=>dialog.querySelector('.xl-source').value==='synthetic'?['Xiangling','Bennett','Xingqiu']:keys;
    row.querySelector('.xl-actor').innerHTML=sourceKeys().map(key=>`<option>${escape(key)}</option>`).join('');
    const update=()=>{const k=row.querySelector('.xl-kind').value;row.querySelector('.xl-contact-label').hidden=!['skill','burst'].includes(k);row.querySelector('.xl-normal-label').hidden=k!=='normal';row.querySelector('.xl-amount-label').hidden=k!=='energy';for(const name of ['actor','element','gauge'])row.querySelector('.xl-'+name+'-label').hidden=k!=='application';};
    row.querySelector('.xl-kind').onchange=update;row.querySelector('.xl-remove').onclick=()=>row.remove();dialog.querySelector('.xl-actions').append(row);update();
  }
  dialog.querySelector('.xl-add').onclick=()=>add();add('skill',0);add('burst',.65);
  let choices=[];
  dialog.querySelector('.xl-source').onchange=()=>{choices=[];for(const select of dialog.querySelectorAll('.xl-actor'))select.innerHTML=(dialog.querySelector('.xl-source').value==='synthetic'?['Xiangling','Bennett','Xingqiu']:keys).map(key=>`<option>${escape(key)}</option>`).join('');dialog.querySelector('.xl-effect').innerHTML='<option value="">No confirmed support effect</option>';calculate();};
  async function calculate(){
    const status=dialog.querySelector('.xl-status'),target=dialog.querySelector('.xl-result'),button=dialog.querySelector('.xl-run');button.disabled=true;
    try {
      const actions=[...dialog.querySelectorAll('.xl-row')].map(row=>{
        const kind=row.querySelector('.xl-kind').value,time=Number(row.querySelector('.xl-time').value),a={kind,frame:Math.round(time*60)};
        if(!Number.isFinite(time)||time<0)throw Error('Enter valid action times.');
        if(kind==='normal')a.normal_index=Number(row.querySelector('.xl-normal').value);
        if(kind==='application'){a.actor=row.querySelector('.xl-actor').value;a.element=row.querySelector('.xl-element').value;a.gauge=Number(row.querySelector('.xl-gauge').value);}
        if(kind==='energy')a.amount=Number(row.querySelector('.xl-amount').value);
        const contacts=row.querySelector('.xl-contacts').value.trim();
        if(['skill','burst'].includes(kind)&&contacts){const values=contacts==='none'?[]:contacts.split(',').map(v=>Number(v.trim()));if(values.some(v=>!Number.isFinite(v)||v<0))throw Error('Contact times must be positive numbers or “none”.');a[kind==='skill'?'guoba_contacts':'spin_contacts']=values.map(v=>Math.round(v*60));}
        return a;
      });
      const synthetic=dialog.querySelector('.xl-source').value==='synthetic';
      const choice=choices.find(e=>`${e.caster}:${e.id}`===dialog.querySelector('.xl-effect').value);
      const support_windows=choice?[{caster:choice.caster,effect_id:choice.id,start_frame:Math.round(Number(dialog.querySelector('.xl-buff-start').value)*60),end_frame:Math.round(Number(dialog.querySelector('.xl-buff-end').value)*60)}]:[];
      const result=await api('/api/rotations/xiangling',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({team:synthetic?['Xiangling','Bennett','Xingqiu']:keys,support_windows,synthetic_reference:synthetic,actions,initial_energy:Number(dialog.querySelector('.xl-energy').value),end_frame:Math.round(Number(dialog.querySelector('.xl-end').value)*60)})});
      const selected=dialog.querySelector('.xl-effect').value;choices=result.available_effects||[];dialog.querySelector('.xl-effect').innerHTML='<option value="">No confirmed support effect</option>'+choices.map(e=>`<option value="${escape(e.caster+':'+e.id)}">${escape(e.caster+' · '+e.name)}${e.magnitude==null?' · magnitude unknown':''}</option>`).join('');dialog.querySelector('.xl-effect').value=selected;
      status.textContent=`${result.build_source}. ${result.total==null?'Total unavailable; review gaps below.':`Modeled damage: ${Math.round(result.total).toLocaleString()}. Final energy: ${result.energy.toFixed(1)}.`}`;
      if(result.rotation_feasible===false)status.textContent+=' Some actions were rejected; inspect the resource log.';
      target.innerHTML=`${result.missing?.length?`<ul>${result.missing.map(m=>`<li>${escape(m)}</li>`).join('')}</ul>`:''}<div class="table-scroll"><table><thead><tr><th>Time</th><th>Hit</th><th>Snapshot</th><th>Pyro application / reaction</th><th>Damage</th></tr></thead><tbody>${(result.events||[]).map(e=>`<tr><td>${e.time.toFixed(3)}</td><td>${escape(e.name)}</td><td>${escape(e.snapshot||'Dynamic')}</td><td>${e.application?'Yes':'No'} · ${escape(e.reaction||'No reaction')}</td><td>${e.damage==null?'Unknown':Math.round(e.damage+e.reaction_damage).toLocaleString()}</td></tr>`).join('')}</tbody></table></div><details><summary>Snapshot and resource log</summary><ul>${(result.log||[]).map(e=>`<li>${e.time.toFixed(3)}s · ${escape(e.kind)} · ${escape(e.reason||e.snapshot||e.action||e.note||'')}${e.effects?` · ${escape(e.effects.join(', ')||'No temporary buffs')}`:''}</li>`).join('')}</ul></details><details><summary>Assumptions and coverage</summary><ul>${[...(result.assumptions||[]),...(result.limitations||[])].map(m=>`<li>${escape(m)}</li>`).join('')}</ul></details>`;
    }catch(error){status.textContent=error.message;target.innerHTML='';}finally{button.disabled=false;}
  }
  dialog.querySelector('.xl-run').onclick=calculate;dialog.showModal();calculate();
}
