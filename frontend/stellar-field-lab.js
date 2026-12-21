import {api,escape} from './ui.js';

export function mountVortexReference(form) {
  const helper=document.createElement('details');
  helper.innerHTML=`<summary>Inspect a confirmed Stellar Vortex timeline</summary><p>Assumes one local area starts with no Vortex. Enter confirmed Stellar Swirl reactions; these are not raw Anemo hits. Each entry is seconds, optionally followed by :attack-name. Multiple target reactions from one attack must share its name and time.</p><div class="formula-control-grid"><label>Observe Vortex at · seconds<input class="vortex-observed" type="number" min="0" max="3600" step="any" placeholder="Unknown"></label><label>Confirmed Stellar Swirl times · optional attack name<textarea class="vortex-events" rows="3" placeholder="Example: 0:first, 1:second, 2:third"></textarea></label></div><button class="polestar-derive" type="button">Inspect and use Vortex level</button><div class="vortex-output" role="status"></div>`;
  form.insertBefore(helper,form.querySelector('.special-contributor'));
  let generation=0;
  for(const name of ['input','change'])helper.addEventListener(name,()=>{
    generation++;helper.querySelector('.vortex-output').textContent='Vortex inputs changed. Inspect this timeline again.';
    form.querySelector('[name="vortex_level"]').value='';
  });
  helper.querySelector('button').addEventListener('click',async()=>{
    const serial=++generation,output=helper.querySelector('.vortex-output');
    const observed=helper.querySelector('input').value;
    if(observed===''){output.textContent='Observation time is required.';return;}
    const entries=helper.querySelector('textarea').value.trim().split(/[,\n]/).map(t=>t.trim()).filter(Boolean);
    const triggers=entries.map((entry,i)=>{
      const [time,attack,...extra]=entry.split(':');
      return {time:time.trim()===''?NaN:Number(time),attack_id:attack?.trim()||`attack-${i}`,event_id:`event-${i}`,extra};
    });
    if(triggers.some(t=>!Number.isFinite(t.time)||t.extra.length)){output.textContent='Use seconds or seconds:attack-name for each entry.';return;}
    output.textContent='Checking the confirmed Vortex timeline…';
    try {
      const result=await api('/api/formulas/special/vortex',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({
        observed_at:Number(observed),triggers:triggers.map(({extra,...t})=>t)})});
      if(serial!==generation||!helper.isConnected)return;
      const level=form.querySelector('[name="vortex_level"]');
      const latest=result.explosions.at(-1);
      level.value=result.missing.length?'':String(result.active?.level||latest?.vortex_level||'');
      level.dispatchEvent(new Event('change',{bubbles:true}));
      output.innerHTML=result.missing.length?`<p>Unknown: ${result.missing.map(escape).join(' ')}</p>`:
        `<p>${result.active?`Current Vortex level ${result.active.level}; ${result.active.additional_triggers} additional triggers. Scheduled explosion ${result.active.scheduled_explosion}s. Its level may change before explosion.`:'No active Vortex at observation time.'}</p>${result.explosions.length?`<ul>${result.explosions.map(e=>`<li>${e.time}s: level ${e.vortex_level} explosion · multiplier ${e.reaction_multiplier} · ${e.premature?'premature':'timed'} · applies 1U Cryo. High-jump opportunity until ${e.high_jump_opportunity_until}s; use is not inferred.</li>`).join('')}</ul>`:''}<p>Formula level uses ${result.active?'the current Vortex':latest?'the last confirmed explosion':'no Vortex'}. Select the corresponding explosion event in the calculator. Initial Anemo damage applies no element; this timeline does not infer damage contributors.</p>`;
    }catch(error){if(serial===generation)output.textContent=error.message;}
  });
}
