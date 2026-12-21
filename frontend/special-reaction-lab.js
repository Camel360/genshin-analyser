import {api,escape} from './ui.js';
import {number} from './analysis.js?v=0.12.0';
import {mountVortexReference} from './stellar-field-lab.js?v=0.12.0';
const reactionNames=['Lunar-Charged','Lunar-Bloom','Lunar-Crystallize','Stellar-Conduct','Stellar-Swirl'];

export function mountSpecialReferences(target,builds,rows) {
  const host=document.createElement('details');host.className='panel special-reference';
  host.innerHTML=`<summary>Lunar & Stellar per-event reference calculator</summary><p>Uses this party’s calculated stats. Select confirmed contributors or the direct attacker, then supply the special modifiers. These references do not infer enablers, applications, timing, resource consumption or kit bonuses.</p><form class="special-form"><div class="formula-control-grid"><label>Reaction<select name="reaction">${reactionNames.map(n=>`<option>${n}</option>`).join('')}</select></label><label>Damage source<select name="kind"><option value="reaction">Shared reaction event</option><option value="direct">Direct character talent hit</option></select></label><label>CRIT calculation<select name="crit_mode"><option value="expected">Expected · independent contributor rolls</option><option value="noncrit">No CRIT</option><option value="crit">All contributors CRIT</option></select></label><label>Enemy elemental resistance (fraction)<input name="resistance" type="number" min="-5" max="10" step="any" value="0.1" required></label><label>Confirmed Polestar applications · 0–12<input name="polestar_hits" type="number" min="0" max="12" step="1" placeholder="Required for direct Stellar-Conduct"></label><label>Stellar Swirl event<select name="swirl_phase"><option value="initial">Initial Anemo hit</option><option value="explosion">Cryo Vortex explosion</option></select></label><label>Confirmed Stellar Vortex level<select name="vortex_level"><option value="">Unset</option><option value="1">1 · explosion multiplier 2</option><option value="2">2 · explosion multiplier 3</option></select></label></div><p>Modifier inputs use fractions: 0.20 means 20%. Leave unknown inputs blank; they will remain unknown. Ordinary elemental/talent/common DMG bonuses and enemy DEF are excluded. CRIT fields can be adjusted for elemental CRIT bonuses.</p>${rows.map((r,i)=>`<fieldset class="special-contributor"><legend><label><input type="checkbox" data-contributor="${i}"> ${escape(r.key)} · confirmed contributor / attacker</label></legend><div class="formula-control-grid">${[['base_bonus','Special base DMG bonus'],['reaction_bonus','Special reaction DMG bonus'],['additive_base','Special additive base damage'],['elevation_bonus','Elevation bonus'],['scaling_base','Direct scaling base · stat × talent multiplier']].map(([name,label])=>`<label>${label}<input data-owner="${i}" data-field="${name}" type="number" min="0" step="any" placeholder="Unknown"></label>`).join('')}<label>Effective CRIT Rate · fraction<input data-owner="${i}" data-field="crit_rate" type="number" min="0" max="1" step="any" value="${Math.min(1,Math.max(0,r.stats.critRate_))}"></label><label>Effective CRIT DMG · fraction<input data-owner="${i}" data-field="crit_damage" type="number" min="0" max="100" step="any" value="${r.stats.critDMG_}"></label></div><p class="helper">Lv. ${builds[i].char.level} · ${number(r.stats.eleMas,1)} EM. Direct scaling base is a talent coefficient multiplied by its stated scaling stat; it can also be a researched sum of split scalings.</p></fieldset>`).join('')}<button class="primary-button" type="submit">Calculate this event</button></form><div class="special-output" role="status"></div><p><a href="https://keqingmains.com/misc/lunar/" target="_blank" rel="noreferrer">KQM Lunar guide & formula images ↗</a> · <a href="https://keqingmains.com/misc/stellar/" target="_blank" rel="noreferrer">KQM Stellar guide & formula images ↗</a></p>`;
  target.append(host);
  const fieldHelper=document.createElement('details');
  fieldHelper.innerHTML=`<summary>Derive Polestar stacks from confirmed applications</summary><p>Assumes one field stays present throughout this interval. Enter only Cryo/Electro applications that passed ICD, once per attack across all targets. Omit the attack that created the field. Applications exactly at a reset remain unknown because same-frame ordering is unverified.</p><div class="formula-control-grid"><label>Field created at · seconds<input class="polestar-created" type="number" min="0" max="3600" step="any" value="0"></label><label>Observe field at · seconds<input class="polestar-observed" type="number" min="0" max="3600" step="any" placeholder="Unknown"></label><label>Confirmed application times · seconds<textarea class="polestar-events" rows="3" placeholder="One time per attack, separated by commas or new lines"></textarea></label></div><button type="button" class="polestar-derive">Derive and use Polestar stacks</button><p class="polestar-output" role="status"></p>`;
  host.querySelector('.special-form').insertBefore(fieldHelper,host.querySelector('.special-contributor'));
  mountVortexReference(host.querySelector('.special-form'));
  let generation=0;
  for(const name of ['input','change'])host.querySelector('form').addEventListener(name,()=>{generation++;host.querySelector('.special-output').textContent='Inputs changed. Calculate this event again.';});
  for(const name of ['input','change'])fieldHelper.addEventListener(name,()=>{
    fieldHelper.querySelector('.polestar-output').textContent='Field inputs changed. Derive the stacks again.';
    host.querySelector('[name="polestar_hits"]').value='';
  });
  fieldHelper.querySelector('button').addEventListener('click',async()=>{
    const serial=++generation, output=fieldHelper.querySelector('.polestar-output');
    host.querySelector('.special-output').textContent='Field inputs changed. Calculate this event again.';
    const created=fieldHelper.querySelector('.polestar-created').value,observed=fieldHelper.querySelector('.polestar-observed').value;
    if(created===''||observed===''){output.textContent='Field creation and observation times are required.';return;}
    const entries=fieldHelper.querySelector('textarea').value.trim().split(/[,\n]/).map(t=>t.trim()).filter(Boolean);
    if(entries.some(t=>!Number.isFinite(Number(t)))){output.textContent='Each application time must be a finite number.';return;}
    output.textContent='Checking the supplied field timeline…';
    try {
      const result=await api('/api/formulas/special/polestar',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({
        created_at:Number(created),observed_at:Number(observed),creation_attack_id:'creation',
        applications:entries.map((t,i)=>({time:Number(t),attack_id:`confirmed-${i}`}))})});
      if(serial!==generation||!host.isConnected)return;
      const input=host.querySelector('[name="polestar_hits"]');
      input.value=result.buffs?String(result.buffs.recorded_applications):'';
      input.dispatchEvent(new Event('change',{bubbles:true}));
      output.textContent=result.buffs?`${result.completed_window.applications} confirmed applications in the completed ${result.completed_window.start}–${result.completed_window.end}s window. Multiplier ${result.buffs.reaction_multiplier}; Cryo/Electro DMG bonus ${number(result.buffs.cryo_electro_damage_bonus*100,1)}%; Physical RES reduction 40%. Buff valid ${result.buffs.valid_from}–${result.buffs.valid_until}s. Current pending window: ${result.current_window_applications} applications.`:result.missing.join(' ');
    }catch(error){if(serial===generation)output.textContent=error.message;}
  });
  host.querySelector('form').addEventListener('submit',async event=>{
    event.preventDefault();const serial=++generation;
    const form=event.currentTarget,data=new FormData(form);
    const contributors=[...form.querySelectorAll('[data-contributor]:checked')].map(input=>{
      const i=Number(input.dataset.contributor),r=rows[i];
      const c={key:r.key,level:builds[i].char.level,em:r.stats.eleMas};
      form.querySelectorAll(`[data-owner="${i}"]`).forEach(field=>c[field.dataset.field]=field.value===''?null:Number(field.value));
      return c;
    });
    const output=host.querySelector('.special-output');
    if(!contributors.length){output.textContent='Select the confirmed contributors or direct attacker.';return;}
    if(data.get('kind')==='direct'&&contributors.length!==1){output.textContent='Choose exactly one attacker for a direct talent hit.';return;}
    const body={reaction:data.get('reaction'),kind:data.get('kind'),crit_mode:data.get('crit_mode'),resistance:Number(data.get('resistance')),contributors,
      polestar_hits:data.get('polestar_hits')===''?null:Number(data.get('polestar_hits')),
      swirl_phase:data.get('swirl_phase'),vortex_level:data.get('vortex_level')===''?null:Number(data.get('vortex_level'))};
    output.textContent='Calculating the supplied reference…';
    try {
      const result=await api('/api/formulas/special',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});
      if(serial!==generation||!host.isConnected)return;
      output.innerHTML=`<h4>${escape(result.reaction)} · ${escape(result.kind)} reference</h4><p><strong>${number(result.value,2)}</strong> damage for this event${result.standard_deviation===undefined?'':` · standard deviation ${number(result.standard_deviation,2)}`}</p>${result.missing.length?`<ul>${result.missing.map(m=>`<li>Missing: ${escape(m)}</li>`).join('')}</ul>`:''}${result.note?`<p>${escape(result.note)}</p>`:''}${result.ranking_method?`<p>${escape(result.ranking_method)} · weights 60%, 30%, 5%, 5%.</p>`:''}<p class="helper">${escape(result.classification)}. Account and rankings remain unchanged.</p>`;
    }catch(error){if(serial===generation)output.textContent=error.message;}
  });
}
