import {escape} from './ui.js';
const flags={skirk_fourth_hit:'Assume the fourth member lands a Hydro/Cryo hit before Skirk',
  skirk_special_burst_used:'Confirm Skirk special Burst (Extinction) before her C2 normal-attack window',
  citlali_frozen_or_melt:'Confirm Frozen/Melt while Citlali’s Itzpapa is present',citlali_shield_active:'Confirm active character has Citlali’s shield/Itzpapa',
  citlali_skill_cast:'Confirm Citlali Skill; ten initial C1 blades enter the shared party pool',
  starcaller_shield_created:'Confirm the Starcaller’s Watch wearer creates a shield',scroll_nightsoul:'Confirm Scroll reaction occurs in the wearer’s Nightsoul Blessing',
  vodyanitsa_horn_hit:'Confirm Vodyanitsa’s Horn hits before the damage window',vodyanitsa_vortex_state:'Confirm Vodyanitsa has a Wandering Vortex state (replaces ordinary C2 CRIT buff)'};
export const teamConditionDefaults={...Object.fromEntries(Object.keys(flags).map(k=>[k,false])),skirk_crossing_sources:[],scroll_reaction_elements:[],skirk_playstyle:'on_field'};
export function validTeamConditions(c) {
  return (c.skirk_playstyle===undefined||['on_field','burst_only'].includes(c.skirk_playstyle))&&Object.keys(flags).every(k=>c[k]===undefined||typeof c[k]==='boolean')&&
    (c.skirk_crossing_sources===undefined||Array.isArray(c.skirk_crossing_sources)&&c.skirk_crossing_sources.length<=3&&c.skirk_crossing_sources.every(k=>typeof k==='string'&&k.length>0&&k.length<=120))&&
    (c.scroll_reaction_elements===undefined||Array.isArray(c.scroll_reaction_elements)&&c.scroll_reaction_elements.length<=3&&c.scroll_reaction_elements.every(e=>['Pyro','Hydro','Cryo','Electro','Anemo','Geo','Dendro'].includes(e)));
}
export function initTeamConditions(onChange) {
  const host=document.createElement('details');host.className='team-trigger-settings';
  host.innerHTML=`<summary>Team passives and equipped support triggers</summary><p>These are explicit reference assumptions. Core damage remains partial. Confirmed Skirk sources are maintained; Citlali uses one shared pool of ten initial blades; unknown simultaneous consumption is reported; Vodyanitsa uses one five-second C2 window. Scroll and signature buffs apply only to actual equipped items.</p><label>Skirk playstyle<select class="skirk-playstyle"><option value="on_field">On-field · retain Skirk as driver</option><option value="burst_only">Burst only · allow another driver; Skirk damage unknown</option></select></label><fieldset><legend>Skirk: core teammates with confirmed Hydro/Cryo hits</legend><div class="crossing-sources"></div></fieldset>${Object.entries(flags).map(([key,label])=>`<label class="condition-toggle"><input type="checkbox" data-team-condition="${key}"> ${label}</label>`).join('')}<fieldset><legend>Confirmed Scroll reaction elements</legend>${['Pyro','Hydro','Cryo','Electro','Anemo','Geo','Dendro'].map(element=>`<label class="condition-toggle"><input type="checkbox" data-scroll-element="${element}"> ${element}</label>`).join('')}</fieldset>`;
  document.querySelector('.combat-settings').append(host);
  host.addEventListener('change',onChange);
  function get() {
    return {skirk_playstyle:host.querySelector('.skirk-playstyle').value,...Object.fromEntries([...host.querySelectorAll('[data-team-condition]')].map(i=>[i.dataset.teamCondition,i.checked])),
      skirk_crossing_sources:[...host.querySelectorAll('[data-crossing-source]:checked')].map(i=>i.dataset.crossingSource),
      scroll_reaction_elements:[...host.querySelectorAll('[data-scroll-element]:checked')].map(i=>i.dataset.scrollElement)};
  }
  return {get,render(core){
    const selected=get().skirk_crossing_sources;
    host.querySelector('.crossing-sources').innerHTML=core.filter(c=>c.key!=='Skirk'&&['Hydro','Cryo'].includes(c.element)).map(c=>`<label class="condition-toggle"><input type="checkbox" data-crossing-source="${escape(c.key)}" ${selected.includes(c.key)?'checked':''}> ${escape(c.name)}</label>`).join('')||'<p>No eligible core members.</p>';
  },restore(conditions){
    host.querySelector('.skirk-playstyle').value=conditions.skirk_playstyle||'on_field';
    host.querySelectorAll('[data-team-condition]').forEach(i=>i.checked=conditions[i.dataset.teamCondition]??false);
    host.querySelectorAll('[data-crossing-source]').forEach(i=>i.checked=(conditions.skirk_crossing_sources||[]).includes(i.dataset.crossingSource));
    host.querySelectorAll('[data-scroll-element]').forEach(i=>i.checked=(conditions.scroll_reaction_elements||[]).includes(i.dataset.scrollElement));
  }};
}
