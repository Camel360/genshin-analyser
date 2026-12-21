import {api,escape} from './ui.js';
import {number} from './analysis.js?v=0.12.0';

export function openEnergyLab(keys,characters) {
  document.querySelector('#energy-dialog')?.remove();
  const party=keys.map(key=>characters.find(c=>c.key===key));
  if(party.some(c=>!c))return;
  const options=party.map(c=>`<option value="${escape(c.key)}">${escape(c.name)}</option>`).join('');
  const dialog=document.createElement('dialog');dialog.id='energy-dialog';
  dialog.innerHTML=`<div class="dialog-heading"><h2>Rotation energy</h2><button class="icon-button" aria-label="Close rotation energy">×</button></div><p>Enter confirmed pickup and action times. Equipped passives respond automatically to supported events. This trace does not change the recommendation ranking.</p><p>No particle generation, travel time, random proc or custom resource is assumed. Times are in seconds; regeneration uses nominal ticks without hitlag.</p><div class="stat-grid">${party.map(c=>`<label>${escape(c.name)} initial energy<input type="number" min="0" max="200" step="0.1" value="0" data-initial-energy="${escape(c.key)}"></label>`).join('')}</div><label>Initially active<select class="energy-active">${options}</select></label><label>Observe until (seconds)<input class="energy-end" type="number" min="0" max="180" value="20" step="0.1"></label><div class="energy-event-list"></div><button class="energy-add">Add confirmed event</button><button class="energy-calculate">Calculate energy trace</button><p class="energy-status" role="status"></p><div class="energy-result"></div><p><a href="https://library.keqingmains.com/combat-mechanics/energy" target="_blank" rel="noreferrer">KQM energy reference ↗</a></p>`;
  document.body.append(dialog);dialog.querySelector('.icon-button').addEventListener('click',()=>dialog.close());
  let next=0;
  function add() {
    const list=dialog.querySelector('.energy-event-list');
    if(list.children.length>=64){dialog.querySelector('.energy-status').textContent='This editor supports up to 64 events.';return;}
    const index=++next,row=document.createElement('fieldset');row.className='energy-event';
    row.innerHTML=`<legend>Confirmed event ${index}</legend><div class="stat-grid"><label>Time<input class="event-time" type="number" min="0" max="180" step="0.01" value="0"></label><label>Event<select class="event-kind"><option value="switch">Switch active character</option><option value="burst">Burst cast</option><option value="particle">Particle pickup</option><option value="orb">Orb pickup</option><option value="flat_energy">Confirmed flat energy</option><option value="nightsoul_burst">Confirmed Nightsoul Burst</option><option value="crit_hit">Confirmed CRIT hit</option></select></label><label>Character<select class="event-actor">${options}</select></label><label>Pickup element<select class="event-element">${['Clear','Pyro','Hydro','Cryo','Electro','Dendro','Anemo','Geo'].map(e=>`<option>${e}</option>`).join('')}</select></label><label>Count / flat energy<input class="event-amount" type="number" min="0.01" max="100" step="0.01" value="1"></label><label>Energy consumed at (optional burst time)<input class="event-consume" type="number" min="0" max="180" step="0.01"></label><label><input class="event-proc" type="checkbox"> Confirm successful Favonius proc</label></div><button class="event-remove">Remove event ${index}</button>`;
    function controls(){const kind=row.querySelector('.event-kind').value;row.querySelector('.event-element').disabled=!['particle','orb'].includes(kind);row.querySelector('.event-amount').disabled=!['particle','orb','flat_energy'].includes(kind);row.querySelector('.event-consume').disabled=kind!=='burst';row.querySelector('.event-proc').disabled=kind!=='crit_hit';for(const input of row.querySelectorAll('.event-element,.event-amount,.event-consume,.event-proc'))input.closest('label').hidden=input.disabled;}
    row.querySelector('.event-kind').addEventListener('change',controls);row.querySelector('.event-remove').addEventListener('click',()=>row.remove());list.append(row);controls();
  }
  async function calculate() {
    const button=dialog.querySelector('.energy-calculate'),status=dialog.querySelector('.energy-status'),target=dialog.querySelector('.energy-result');button.disabled=true;
    try {
      for(const input of dialog.querySelectorAll('input[type="number"]'))if(!input.disabled&&!input.checkValidity())throw new Error(`${input.closest('label').textContent.trim()}: ${input.validationMessage}`);
      const events=[...dialog.querySelectorAll('.energy-event')].map(row=>{
        const kind=row.querySelector('.event-kind').value,e={time:Number(row.querySelector('.event-time').value),kind,actor:row.querySelector('.event-actor').value};
        if(['particle','orb'].includes(kind))e.element=row.querySelector('.event-element').value;
        if(['particle','orb','flat_energy'].includes(kind))e.amount=Number(row.querySelector('.event-amount').value);
        if(kind==='crit_hit')e.proc_confirmed=row.querySelector('.event-proc').checked;
        if(kind==='burst'&&row.querySelector('.event-consume').value!=='')e.energy_consumed_at=Number(row.querySelector('.event-consume').value);
        return e;
      });
      const end=Number(dialog.querySelector('.energy-end').value);
      if(events.some(e=>e.time>end))throw new Error('Every event must occur before the observation time.');
      if(events.some(e=>e.energy_consumed_at!==undefined&&e.energy_consumed_at<e.time))throw new Error('Burst energy consumption cannot precede its cast.');
      if(events.some(e=>['particle','orb'].includes(e.kind)&&e.amount%1!==0))throw new Error('Confirmed particle and orb counts must be whole numbers.');
      const initial_energy=Object.fromEntries([...dialog.querySelectorAll('[data-initial-energy]')].map(i=>[i.dataset.initialEnergy,i.value===''?null:Number(i.value)]));
      const result=await api('/api/rotations/energy',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({team:keys,initial_energy,initial_active:dialog.querySelector('.energy-active').value,events,end_time:Number(dialog.querySelector('.energy-end').value)})});
      status.textContent=!result.burst_casts?'No burst casts supplied. Final energy is shown below.':result.rotation_feasible===null?'Readiness unknown: unresolved inputs or mechanics.':result.rotation_feasible?'Energy permits the supplied burst casts under these assumptions.':'At least one burst cast fails the supplied energy, active-character or cooldown conditions.';
      target.innerHTML=`<div class="stat-grid">${party.map(c=>`<span>${escape(c.name)} final energy<strong>${number(result.energy[c.key],1)}</strong></span>`).join('')}</div>${result.missing.length?`<ul>${result.missing.map(m=>`<li>${escape(m)}</li>`).join('')}</ul>`:''}<div class="table-scroll"><table><thead><tr><th>Time</th><th>Character / event</th><th>Source / outcome</th><th>Energy accepted</th></tr></thead><tbody>${result.events.map(e=>`<tr><td>${number(e.time,2)}</td><td>${escape(e.actor)}<small>${escape(e.kind)}</small></td><td>${escape(e.source||e.status||e.note||'')} ${e.kind==='particle_generated'?escape(e.count+' '+e.element+' particles generated; pickup not inferred'):''}${e.kind==='potential_healing'?escape('Potential '+number(e.max_hp_ratio*100,1)+'% recipient HP; effective healing unmodeled'):''}</td><td>${e.accepted===undefined?'—':number(e.accepted,2)}</td></tr>`).join('')}</tbody></table></div><details><summary>Coverage and timing limits</summary><ul>${result.limitations.map(m=>`<li>${escape(m)}</li>`).join('')}</ul></details>`;
    }catch(error){status.textContent=error.message;target.innerHTML='';}finally{button.disabled=false;}
  }
  dialog.querySelector('.energy-add').addEventListener('click',add);dialog.querySelector('.energy-calculate').addEventListener('click',calculate);dialog.showModal();calculate();
}
