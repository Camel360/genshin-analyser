import {api,escape} from './ui.js';
import {number} from './analysis.js?v=0.12.0';
export function initSimulationResults() {
  const input=document.querySelector('#simulation-result-file');
  const status=document.querySelector('#simulation-result-status');
  const output=document.querySelector('#simulation-result-content');
  let generation=0;
  input.addEventListener('change',async()=>{
    const file=input.files[0];if(!file)return;
    const request=++generation;output.replaceChildren();
    if(file.size>10*1024*1024){status.textContent='Result exceeds 10 MiB.';input.value='';return;}
    status.textContent='Inspecting the local result; rankings are unchanged…';
    try {
      const result=await api('/api/simulation/results/inspect',{method:'POST',headers:{'Content-Type':'application/json'},body:file});
      if(request!==generation)return;
      status.textContent=result.warning;
      output.innerHTML=`<p><strong>Imported file:</strong> ${escape(file.name)}. This file is not automatically matched to your active account.</p><h3>${number(result.dps.mean)} external simulated team DPS</h3><p>Standard deviation: ${number(result.dps.sd)} · ${result.iterations} iterations · ${number(result.duration.mean,1)} seconds</p><p class="helper">Engine ${escape(result.engine_commit)} · schema ${escape(result.schema)}. ${result.engine_validated?'CLI version tested with synthetic exports.':'This engine version has not been tested with Team Lab.'}</p><div class="table-scroll"><table><thead><tr><th>Simulated character</th><th>Mean DPS</th><th>Standard deviation</th></tr></thead><tbody>${result.characters.map(c=>`<tr><th>${escape(c.name)}</th><td>${number(c.dps.mean)}</td><td>${number(c.dps.sd)}</td></tr>`).join('')}</tbody></table></div><p>${result.failed_actions.length?escape(result.failed_actions.map(f=>`${f.character}: ${f.reason} (${number(f.mean,1)} mean)`).join('; ')):'No nonzero failed actions reported.'}</p>${result.warnings_present?'<p>Engine warnings were reported; review the original result before drawing conclusions.</p>':''}<details><summary>Inspect simulated builds and action script</summary><pre>${escape(result.config)}</pre></details>`;
      const breakdown=document.createElement('details');
      const sourceRows=(groups,target=false)=>groups.flatMap(group=>Object.entries(group.values).filter(([,value])=>value.mean>0).map(([source,value])=>`<tr><th>${escape(target?'Target '+(group.index+1):result.characters[group.index]?.name||'Unknown actor')}</th><td>${escape(source)}</td><td>${number(value.mean,2)}</td></tr>`)).join('');
      const table=(title,rows,unit)=>`<h4>${title}</h4>${rows?`<div class="table-scroll"><table><thead><tr><th>Actor / target</th><th>Source</th><th>${unit}</th></tr></thead><tbody>${rows}</tbody></table></div>`:'<p>No nonzero values reported.</p>'}`;
      breakdown.innerHTML='<summary>Reaction triggers, aura and energy in this simulation</summary><p class="helper">These are engine-reported outcomes for the imported script, not application-count guesses or current-account guarantees. Trigger attribution does not establish exclusive damage ownership for reactions with multiple contributors.</p>'+table('Reaction triggers by actor',sourceRows(result.reaction_ownership),'Mean count')+table('Aura uptime by target',sourceRows(result.aura_uptime,true),'Engine-reported %')+table('Energy received by actor and source',sourceRows(result.energy_received),'Mean energy')+'<h4>Field time</h4><ul>'+result.field_time.map((value,index)=>`<li>${escape(result.characters[index].name)}: ${number(value.mean,2)} seconds</li>`).join('')+'</ul>';
      output.append(breakdown);
    }catch(error){if(request===generation)status.textContent=error.message;}
    finally{input.value='';}
  });
}
