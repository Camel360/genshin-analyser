import {api,escape} from './ui.js';
import {number} from './analysis.js?v=0.12.0';
import {mountSpecialReferences} from './special-reaction-lab.js?v=0.12.0';
let libraryPromise;
const library=()=>libraryPromise ||= import('./vendor/formula-library.mjs?v=0.12.0');
const readable=text=>String(text||'').replaceAll('_',' ').replace(/([a-z])([A-Z])/g,'$1 $2');

export async function openFormulaLab(keys, owned=true, activeKey=null) {
  let dialog=document.querySelector('#formula-dialog');
  if (!dialog) {
    dialog=document.createElement('dialog');dialog.id='formula-dialog';
    dialog.innerHTML='<div class="dialog-heading"><h2>Character & team formulas</h2><button class="icon-button" aria-label="Close formula calculator">×</button></div><div id="formula-content"></div>';
    document.body.append(dialog);dialog.querySelector('button').addEventListener('click',()=>dialog.close());
  }
  const target=dialog.querySelector('#formula-content');
  target.textContent='Loading the local formula library…';dialog.showModal();
  try {
    const math=await library();
    let builds,sourceWarnings=[];
    if (owned) {
      const response=await api('/api/formulas/builds',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({team:keys})});
      const failures=response.builds.filter(b=>b.errors.length);
      if (failures.length) throw new Error(failures.map(b=>b.key+': '+b.errors.join(' ')).join('\n'));
      builds=response.builds.map(b=>b.build);
      sourceWarnings=response.builds.flatMap(b=>(b.warnings||[]).map(w=>b.key+': '+w));
    } else builds=keys.map(key=>math.syntheticBuild(key));
    const controls=[];
    for (const p of builds) {
      const sheets=[p.char.key,p.weapon.key,...new Set(p.artifacts.map(a=>a.set))];
      for (const sheet of sheets) for (const [name,def] of Object.entries(math.conditionalDefinitions[sheet]||{})) controls.push({character:p.char.key,sheet,name,def});
    }
    target.innerHTML=`<p>${owned?'Your equipped builds':'Synthetic source reference · Lv. 90 · C0 · base talents 9 · starter weapon · no artifacts'}. No equipment is substituted. One level-90 enemy at 10% resistance; expected CRIT.</p><p class="helper">These are conditional per-hit damage, healing, shield and stat formulas. They do not establish total-team DPS, uptime, application rates or energy sustainability. Conditional effects begin unset. Confirm the named states using the linked character sources.</p><label>Active character <select id="formula-active">${keys.map(k=>`<option value="${escape(k)}" ${k===activeKey?'selected':''}>${escape(k)}</option>`).join('')}</select></label><details class="formula-conditions"><summary>Confirm character, weapon and artifact conditions (${controls.length})</summary><div class="formula-control-grid">${controls.map((c,i)=>`<label>${escape(readable(c.character))} · ${escape(readable(c.sheet))}<strong>${escape(readable(c.name))}</strong>${c.def.type==='bool'?`<input type="checkbox" data-condition="${i}">`:c.def.type==='list'?`<select data-condition="${i}"><option value="">Unset</option>${c.def.list.map(v=>`<option value="${escape(v)}">${escape(readable(v))}</option>`).join('')}</select>`:`<input type="number" data-condition="${i}" min="${c.def.min}" max="${c.def.max}" step="${c.def.int_only?1:'any'}" placeholder="Unset">`}</label>`).join('')}</div></details><p class="formula-status" role="status"></p><div class="formula-values"></div><p class="helper">Library snapshot ${math.sourceCommit}. <a href="/static/vendor/genshin-optimizer-LICENSE.txt" target="_blank" rel="noreferrer">Genshin Optimizer · MIT license</a>. No live service or simulator is contacted.</p>`;
    function calculate() {
      const selections=[];
      target.querySelectorAll('[data-condition]').forEach(input=>{
        const c=controls[Number(input.dataset.condition)];
        if (c.def.type==='bool'?!input.checked:input.value==='') return;
        selections.push({character:c.character,sheet:c.sheet,name:c.name,value:c.def.type==='list'?input.value:c.def.type==='bool'?1:Number(input.value)});
      });
      try {
        const result=math.evaluate(builds,{active_key:target.querySelector('#formula-active').value,conditions:selections});
        target.querySelector('.formula-status').textContent='Calculated locally. '+selections.length+' confirmed condition states.';
        target.querySelector('.formula-values').innerHTML=result.rows.map(row=>{
          const errors=[...sourceWarnings.filter(w=>w.startsWith(row.key+': ')),...row.errors,...row.formulas.filter(f=>f.status==='unavailable').map(f=>(f.name||f.type)+': source formula unavailable at this investment')];
          const stats=[['HP',row.stats.hp],['ATK',row.stats.atk],['DEF',row.stats.def],['EM',row.stats.eleMas],['ER %',(1+row.stats.enerRech_)*100],['CRIT Rate %',row.stats.critRate_*100],['CRIT DMG %',row.stats.critDMG_*100],['Attack speed bonus %',row.stats.atkSPD_*100]];
          const formulas=row.formulas.filter(f=>f.name&&f.sheet!=='static');
          const reactions=row.formulas.filter(f=>f.name&&f.sheet==='static');
          return `<section class="panel"><h3>${escape(readable(row.key))}</h3><p><a href="https://github.com/frzyc/genshin-optimizer/blob/${math.sourceCommit}/libs/gi/formula/src/data/char/${encodeURIComponent(row.key)}.ts" target="_blank" rel="noreferrer">Executable formula source ↗</a></p><div class="stat-grid">${stats.map(([label,val])=>`<span>${label}<strong>${number(val,1)}</strong></span>`).join('')}</div>${errors.length?`<ul>${errors.map(e=>`<li>${escape(e)}</li>`).join('')}</ul>`:''}<h4>Available per-hit and support formulas</h4><div class="table-scroll"><table><thead><tr><th>Source / formula</th><th>Category / element</th><th>Conditional value</th></tr></thead><tbody>${formulas.map(f=>`<tr><td>${escape(readable(f.name))}<small>${escape(f.sheet)}</small></td><td>${escape(f.type)}<small>${escape([f.move,f.element].filter(Boolean).join(' · '))}</small></td><td>${number(f.value,2)}<small>${escape(f.note||'')}</small></td></tr>`).join('')}</tbody></table></div><p class="helper">Listed variants are alternatives or individual events. Their values must not be added together as a rotation. Shield values follow the source formula’s absorption convention.</p><details><summary>Isolated reaction references · ownership unmodeled</summary><p>No application timeline or ownership is established. Unknown newer shared Lunar/Stellar formulas remain unavailable. EC is one damage tick.</p><ul>${reactions.map(f=>`<li>${escape(readable(f.name))}: ${f.status==='unsupported'?'Unavailable · shared formula not verified':number(f.value,2)}</li>`).join('')}</ul></details></section>`;
        }).join('');
        mountSpecialReferences(target.querySelector('.formula-values'),builds,result.rows);
      } catch(error) {target.querySelector('.formula-status').textContent=error.message;target.querySelector('.formula-values').innerHTML='';}
    }
    target.querySelectorAll('input,select').forEach(input=>input.addEventListener('change',calculate));calculate();
  } catch(error) {target.textContent=error.message;}
}
