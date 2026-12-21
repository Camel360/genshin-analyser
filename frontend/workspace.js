import {api,escape} from './ui.js';
import {number} from './analysis.js?v=0.12.0';
import {teamConditionDefaults,validTeamConditions} from './team-conditions.js?v=0.12.0';
const $=s=>document.querySelector(s);
const STORAGE='genshin-team-lab.scenarios.v1';
const modes=['synergy','damage','survivability','reaction'];
const defaults={...teamConditionDefaults,hp_fraction:1,draconic_stacks:0,marechaussee_stacks:0,counter_charges:0,equipment_triggers:false,furina_fanfare:0,jean_particle_pickup:false};
function validSetup(s) {
  return s && Array.isArray(s.team) && s.team.length===3 && new Set(s.team).size===3 && s.team.every(k=>typeof k==='string' && k.length<=120) && modes.includes(s.mode)
    && (s.driver===null || s.team.includes(s.driver)) && [null,'Pyro','Hydro','Electro','Cryo'].includes(s.swirl_element)
    && s.conditions && [1,.7,.5,.3].includes(s.conditions.hp_fraction)
    && ['draconic_stacks','marechaussee_stacks','counter_charges'].every(k=>Number.isInteger(s.conditions[k]) && s.conditions[k]>=0 && s.conditions[k]<=(k==='counter_charges'?2:3))
    && typeof s.conditions.equipment_triggers==='boolean'
    && (s.conditions.furina_fanfare===undefined || Number.isInteger(s.conditions.furina_fanfare) && s.conditions.furina_fanfare>=0 && s.conditions.furina_fanfare<=400)
    && (s.conditions.jean_particle_pickup===undefined || typeof s.conditions.jean_particle_pickup==='boolean') && validTeamConditions(s.conditions);
}
function download(name,text,type='application/json') {
  const url=URL.createObjectURL(new Blob([text],{type})); const a=document.createElement('a');
  a.href=url; a.download=name; a.click(); setTimeout(()=>URL.revokeObjectURL(url),1000);
}
export function initWorkspace({getSetup,restore,ownedKeys}) {
  let selected=[],response=null,compareRequest=0,lastComparison=null,draft=null,saved=[],simulationRequest=0,simulationReturnFocus=null;
  const status=text=>$('#scenario-status').textContent=text;
  try { const data=JSON.parse(localStorage.getItem(STORAGE)||'[]'); if(Array.isArray(data)) saved=data.filter(s=>typeof s.name==='string' && s.name.length<=60 && validSetup(s.setup)).slice(0,10); }
  catch { status('Saved scenarios could not be read. The active account is unaffected.'); }
  function renderSaved() { $('#saved-scenario').innerHTML='<option value="">Choose a saved scenario…</option>'+saved.map((s,i)=>`<option value="${i}">${escape(s.name)}</option>`).join(''); }
  function persist() { try { localStorage.setItem(STORAGE,JSON.stringify(saved)); renderSaved(); return true; } catch { status('Browser storage unavailable; scenario was not saved.'); return false; } }
  $('#save-scenario').addEventListener('click',()=>{
    const name=$('#scenario-name').value.trim(); const setup=getSetup();
    if(!name || !validSetup(setup)) { status('Choose three characters and enter a scenario name.'); return; }
    const item={name:name.slice(0,60),setup,mechanics_version:response?.mechanics_version||'unknown'};
    const duplicate=saved.findIndex(s=>s.name===item.name);
    if(duplicate>=0) saved[duplicate]=item; else saved=[item,...saved].slice(0,10);
    if(persist()) status('Scenario saved in this browser. Account builds are recalculated when loaded.');
  });
  $('#load-scenario').addEventListener('click',()=>{
    const index=$('#saved-scenario').value; const item=index===''?null:saved[Number(index)]; if(!item) { status('Choose a saved scenario.'); return; }
    if(item.setup.team.some(k=>!ownedKeys().includes(k))) { status('This scenario includes characters absent from the active account. Import the matching account to load it.'); return; }
    selected=[]; restore(item.setup);
    status('Loaded '+item.name+'. Recalculated using the current account and mechanics; old results were not reused.');
  });
  $('#remove-scenario').addEventListener('click',()=>{
    const value=$('#saved-scenario').value; if(value==='') return;
    const removed=saved.splice(Number(value),1)[0]; if(persist()) status('Removed '+removed.name+' from browser scenarios.');
  });
  $('#scenario-preset').addEventListener('change',()=>{
    const preset=$('#scenario-preset').value; if(!preset) return;
    const setup=getSetup(); setup.conditions={...defaults};
    const presetLabel=$('#scenario-preset').selectedOptions[0].textContent;
    if(preset==='low_hp') setup.conditions.hp_fraction=.3;
    if(preset==='counter') setup.conditions.counter_charges=2;
    restore(setup); status('Applied '+presetLabel+'. Other conditional stacks and item triggers reset to conservative defaults.');
  });
  $('#clear-comparison').addEventListener('click',()=>{selected=[];renderComparison();syncButtons();});
  function syncButtons() { document.querySelectorAll('[data-compare]').forEach(button=>{
    const chosen=selected.includes(button.dataset.compare); button.setAttribute('aria-pressed',String(chosen));
    button.textContent=chosen?'Remove '+button.dataset.name+' from comparison':'Compare '+button.dataset.name;
  }); }
  $('#results').addEventListener('click',event=>{
    const button=event.target.closest('[data-compare]'); if(!button) return;
    const key=button.dataset.compare;
    if(selected.includes(key)) selected=selected.filter(k=>k!==key);
    else if(selected.length<3) selected.push(key);
    else { $('#compare-status').textContent='Up to three candidates. Remove one before adding another.'; return; }
    syncButtons(); renderComparison();
  });
  async function renderComparison() {
    const request=++compareRequest; lastComparison=null;
    $('#comparison-panel').hidden=selected.length===0; $('#comparison-content').innerHTML=''; $('#export-comparison').disabled=true;
    $('#compare-status').textContent=selected.length+' / 3 selected. '+(selected.length<2?'Add one more candidate for a side-by-side comparison.':'Recalculating with the current setup…');
    $('#prepare-simulation').disabled=!selected.length;
    $('#prepare-build').disabled=!selected.length;
    if(selected.length<2 || !response) return;
    try {
      const data=await api('/api/compare',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({...getSetup(),candidates:selected})});
      if(request!==compareRequest) return; lastComparison=data;
      const headers=data.candidates.map(r=>`<th>${escape(r.character.name)}<small>${escape(r.confidence)}<br>Driver: ${escape(r.context.driver_name)}</small></th>`).join('');
      const rows=data.metrics.map(m=>`<tr><th>${escape(m.label)}</th>${m.values.map((v,i)=>`<td><span class="mobile-candidate">${escape(data.candidates[i].character.name)}<small>Driver: ${escape(data.candidates[i].context.driver_name)}</small></span>${number(v)}${i?`<small>${m.delta_from_first[i]===null?'Difference unknown':(m.delta_from_first[i]>=0?'+':'')+number(m.delta_from_first[i])+' vs first'}</small>`:''}</td>`).join('')}</tr>`).join('');
      const fit=data.candidates.map(r=>`<div><h4>${escape(r.character.name)}</h4><p>${escape(r.benefits[0]||'Insufficient implemented data for this goal.')}</p><p class="helper">Core damage coverage ${r.damage_estimate.coverage}/3 · ${r.effects.length} supported buffs/debuffs. ${escape(r.drawbacks.find(s=>s.includes('competes'))||r.drawbacks.find(s=>s.includes('omitted'))||'See expanded candidate details for limitations.')}</p></div>`).join('');
      $('#comparison-content').innerHTML=`<div class="table-scroll"><table><thead><tr><th>20s reference quantities</th>${headers}</tr></thead><tbody>${rows}</tbody></table></div><div class="comparison-fit">${fit}</div><ul>${data.warnings.map(w=>`<li>${escape(w)}</li>`).join('')}</ul>`;
      $('#compare-status').textContent='Same selected core and combat conditions. Unknown values remain unknown.'; $('#export-comparison').disabled=false;
    } catch(error) { if(request===compareRequest) $('#compare-status').textContent=error.message; }
  }
  $('#export-comparison').addEventListener('click',()=>{
    if(!lastComparison) return;
    const d=lastComparison; download('team-lab-comparison.json',JSON.stringify({team:d.team,mode:d.mode,conditions:d.conditions,mechanics_version:d.mechanics_version,data_version:d.data_version,metrics:d.metrics,warnings:d.warnings,
      candidates:d.candidates.map(r=>({key:r.character.key,name:r.character.name,confidence:r.confidence,context:r.context,coverage:r.damage_estimate.coverage}))},null,2));
  });
  async function prepareExport(buildOnly=false) {
    if(!selected.length) return; draft=null; $('#download-simulation').disabled=true; $('#simulation-content').textContent='Checking the first shortlisted candidate…'; $('#simulation-dialog').showModal();
    const request=++simulationRequest;simulationReturnFocus=buildOnly?$('#prepare-build'):$('#prepare-simulation');
    try { const data=await api('/api/simulation/'+(buildOnly?'build':'draft'),{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({...getSetup(),candidate:selected[0]})});
      if(request!==simulationRequest || !$('#simulation-dialog').open)return;
      draft=data.config; $('#simulation-content').innerHTML=data.supported?`<p>${escape(data.status)}. This export has not been executed.</p><ul>${data.assumptions.map(s=>`<li>${escape(s)}</li>`).join('')}</ul><label>Review local config<textarea readonly rows="18">${escape(data.config)}</textarea></label>`:`<p>Export blocked; no build substitutions.</p><ul>${data.errors.map(s=>`<li>${escape(s)}</li>`).join('')}</ul>`;
      $('#download-simulation').disabled=!data.supported;
    } catch(error) { if(request===simulationRequest && $('#simulation-dialog').open)$('#simulation-content').textContent=error.message; }
  }
  $('#prepare-simulation').addEventListener('click',()=>prepareExport(false));
  $('#prepare-build').addEventListener('click',()=>prepareExport(true));
  $('#download-simulation').addEventListener('click',()=>{if(draft) download('team-lab-gcsim-draft.txt',draft,'text/plain');});
  $('#close-simulation').addEventListener('click',()=>$('#simulation-dialog').close());
  $('#simulation-dialog').addEventListener('close',()=>{++simulationRequest;if(simulationReturnFocus?.isConnected)simulationReturnFocus.focus();});
  renderSaved();
  return {refreshButtons:syncButtons,setResults(data){response=data;selected=selected.filter(k=>data.results.some(r=>r.character.key===k));syncButtons();renderComparison();},
    invalidate(){++compareRequest;response=null;lastComparison=null;$('#export-comparison').disabled=true;$('#prepare-simulation').disabled=true;$('#prepare-build').disabled=true;$('#comparison-content').innerHTML='';$('#compare-status').textContent='Recalculating the current setup…';},
    clear(){selected=[];++compareRequest;lastComparison=null;$('#comparison-panel').hidden=true;$('#export-comparison').disabled=true;}};
}
