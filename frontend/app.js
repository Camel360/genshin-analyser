import {openPartyTimeline} from './party-timeline.js?v=0.12.0';
import {openXianglingLab} from './xiangling-lab.js?v=0.12.0';
import {openEnergyLab} from './energy-lab.js?v=0.12.0';
import {initTeamConditions} from './team-conditions.js?v=0.12.0';
import {openFormulaLab} from './formula-lab.js?v=0.12.0';
import {initExplanations} from './explanations.js?v=0.12.0';
import {initSimulationResults} from './simulation.js?v=0.12.0';
import {initWorkspace} from './workspace.js?v=0.12.0';
import {escape, avatar, api} from './ui.js';
import {buildDetails, renderInventoryCards, renderImportSummary, renderDataExplorer} from './inventory.js?v=0.12.0';
import {renderAnalysis,number} from './analysis.js?v=0.12.0';
const $ = selector => document.querySelector(selector);
document.querySelector('.skip-link').addEventListener('click',event=>{event.preventDefault();$('#page-title').focus();$('#page-title').scrollIntoView({block:'start'});});
const modes = [
  {key: 'synergy', name: 'Best Overall Synergy', icon: '✦', description: 'Balance modeled gains, defense and practical fit. Heuristic.'},
  {key: 'damage', name: 'Maximum Damage', icon: '↗', description: 'Estimate gains to supported team actions, including buffs.'},
  {key: 'survivability', name: 'Survivability', icon: '◇', description: 'Account-based shield, healing and mitigation capacity.'},
  {key: 'reaction', name: 'Elemental Reaction Synergy', icon: '◈', description: 'ICD-filtered applications, triggers and useful reaction buffs.'},
];
let account;
let characters = [];
let team = [];
let mode = 'synergy';
let activeSlot = 0;
let category = 'characters';
let requestNumber = 0;
let accountReady = false;
let latestResults=null;
let resultPage=0;
const RESULT_PAGE_SIZE=24;
const find = key => characters.find(c => c.key === key);
const travelerKeys = new Set(['Anemo','Geo','Electro','Dendro','Hydro','Pyro','Cryo'].map(e => 'Traveler' + e));
const identity = key => travelerKeys.has(key) ? 'Traveler' : key;
const date = value => value ? new Date(value).toLocaleString() : 'No active import';
const teamConditions=initTeamConditions(()=>{$('#scenario-preset').value='';renderPreview();});
function currentSetup() { return {team:[...team],mode,driver:$('#driver').value||null,swirl_element:$('#swirl-element').value||null,conditions:{...teamConditions.get(),hp_fraction:Number($('#reference-hp').value),draconic_stacks:Number($('#draconic-stacks').value),marechaussee_stacks:Number($('#marechaussee-stacks').value),counter_charges:Number($('#counter-charges').value),equipment_triggers:$('#equipment-triggers').checked,furina_fanfare:Number($('#furina-fanfare').value),jean_particle_pickup:$('#jean-particle-pickup').checked}}; }
function restoreSetup(setup) { $('#scenario-preset').value=''; team=[...setup.team]; mode=setup.mode; renderSlots(); $('#driver').value=setup.driver||''; $('#swirl-element').value=setup.swirl_element||''; $('#reference-hp').value=String(setup.conditions.hp_fraction); $('#draconic-stacks').value=String(setup.conditions.draconic_stacks); $('#marechaussee-stacks').value=String(setup.conditions.marechaussee_stacks); $('#counter-charges').value=String(setup.conditions.counter_charges); $('#equipment-triggers').checked=setup.conditions.equipment_triggers; $('#furina-fanfare').value=String(setup.conditions.furina_fanfare??0); $('#jean-particle-pickup').checked=setup.conditions.jean_particle_pickup??false; teamConditions.restore(setup.conditions); renderModes(); renderPreview(); }
const explanations=initExplanations(currentSetup);
initSimulationResults();
const workspace=initWorkspace({getSetup:currentSetup,restore:restoreSetup,ownedKeys:()=>characters.map(c=>c.key)});
function showError(error) { $('#error').textContent = error.message; $('#error').hidden = false; }

function defaultTeam() {
  const preferred = ['Xiangling', 'Xingqiu', 'Sucrose'].filter(key => find(key));
  const seen = new Set();
  return [...preferred, ...characters.map(c => c.key)].filter(key => { if (seen.has(identity(key))) return false; seen.add(identity(key)); return true; }).slice(0, 3);
}

function applyAccount(data) {
  ++requestNumber; workspace.clear(); explanations.invalidate(); latestResults=null; $('#candidate-search').value=''; account = data; characters = data.characters; accountReady = true;
  $('#inventory-search').value = '';
  team = team.filter(key => find(key));
  if (team.length !== 3) team = defaultTeam();
  const imported = data.kind === 'imported';
  $('#account-pill').textContent = imported ? '◉  Local GOOD account' : '◉  Synthetic demo';
  $('#account-heading').textContent = imported ? `Your inventory · GOOD v${data.good_version}` : 'Explore the sample, or bring your account.';
  $('#import-button').textContent = imported ? 'Replace account JSON ↗' : 'Import GOOD file ↗';
  $('#data-label').textContent = `${characters.length} ${imported ? 'owned' : 'sample'} characters`;
  $('.data-status small').textContent = imported ? `Imported ${date(data.imported_at)}` : 'No active import';
  $('#inventory-heading').textContent = imported ? 'Your account inventory' : 'Synthetic account inventory';
  $('#inventory-note').textContent = imported ? 'Exported investment and equipment are preserved. Baseline stats include supported curves, artifact values and simple set bonuses; unsupported effects remain explicit.' : 'This synthetic account uses full numeric equipment for testing the same engine. Import GOOD to calculate your own builds.';
  $('#scope-note').textContent = 'Composition conflicts and field competition are screened before partial scores. Support profiles include Skirk, Escoffier, Citlali and Vodyanitsa. Coverage is reported for each setup. Baseline stats and supported effects use account investment. Direct damage is a partial reference estimate; full aura timelines and rotations remain unmodeled.';
  $('#storage-note').textContent = imported ? `Local GOOD v${data.good_version} import · ${date(data.imported_at)}` : 'Demo active · previous imports remain in local storage';
  renderImportSummary(data); renderSlots(); renderInventory(); renderPreview();
  window.dispatchEvent(new CustomEvent('account-changed', {detail: data.characters.map(c => c.key)}));
}

function renderModes() {
  $('#modes').innerHTML = modes.map(m => `<label class="mode-card"><input type="radio" name="optimization" value="${m.key}" ${mode === m.key ? 'checked' : ''}><span class="mode-icon">${m.icon}</span><strong>${m.name}</strong><span>${m.description}</span></label>`).join('');
  $('#modes').querySelectorAll('input').forEach(input => input.addEventListener('change', () => { mode = input.value; renderPreview(); }));
}

function renderSlots() {
  teamConditions.render(team.map(find).filter(Boolean));
  $('#slots').innerHTML = [0, 1, 2].map(index => {
    const c = find(team[index]);
    if (!c) return `<button class="team-slot unknown" data-slot="${index}" aria-label="Choose slot ${index + 1}"><span class="slot-top">CORE 0${index + 1}</span><span class="question">+</span><strong>Choose a character</strong><span>From your active account</span></button>`;
    return `<button class="team-slot ${escape(c.element.toLowerCase())}" data-slot="${index}" aria-label="Change slot ${index + 1}, ${escape(c.name)}"><span class="slot-top">CORE 0${index + 1}<span class="constellation">C${c.constellation}</span></span>${avatar(c, 'large')}<strong>${escape(c.name)}</strong><span>${escape(c.element)} · Lv. ${c.level}</span><small>${escape(c.weapon)}${c.refinement ? ` · R${c.refinement}` : ''}</small><span class="slot-action">Change character ↗</span></button>`;
  }).join('') + '<div class="team-slot unknown"><span class="slot-top">FOURTH SLOT</span><span class="question">?</span><strong>The missing piece</strong><span>Explore a complement</span><small>Ranked by your selected goal</small><span class="slot-action">↓ Discover below</span></div>';
  $('#slots').querySelectorAll('button').forEach(button => button.addEventListener('click', () => {
    activeSlot = Number(button.dataset.slot); $('#search').value = ''; $('#element').value = ''; renderPicker(); $('#picker').showModal(); $('#search').focus();
  }));
  const selectedDriver=$('#driver').value;
  $('#driver').innerHTML='<option value="">Auto</option>'+team.filter(Boolean).map(key=>`<option value="${escape(key)}">${escape(find(key).name)}</option>`).join('');
  $('#driver').value=team.includes(selectedDriver)?selectedDriver:'';
}

function renderPicker() {
  const query = $('#search').value.trim().toLowerCase();
  const element = $('#element').value;
  const matches = characters.filter(c => c.name.toLowerCase().includes(query) && (!element || c.element === element));
  $('#picker .eyebrow').textContent = account.kind === 'imported' ? 'OWNED CHARACTERS' : 'SAMPLE ACCOUNT';
  $('#picker-list').innerHTML = matches.map(c => {
    const selected = team.includes(c.key) || team.some((key, i) => i !== activeSlot && identity(key) === identity(c.key));
    return `<button class="picker-character" data-character="${escape(c.key)}" ${selected ? 'disabled' : ''}>${avatar(c)}<span><strong>${escape(c.name)}</strong><small>${escape(c.element)} · Lv. ${c.level} · C${c.constellation}${selected ? ' · Selected' : ''}</small></span><span>+</span></button>`;
  }).join('') || '<p class="helper">No matching owned characters. Import an account containing characters to build a team.</p>';
  $('#picker-list').querySelectorAll('button:not([disabled])').forEach(button => button.addEventListener('click', () => { team[activeSlot] = button.dataset.character; $('#picker').close(); renderSlots(); renderPreview(); }));
}

async function renderPreview() {
  if (!accountReady) return;
  workspace.invalidate(); explanations.invalidate();
  const requestId = ++requestNumber;
  $('#error').hidden = true;
  $('#results-title').textContent = modes.find(m => m.key === mode).name;
  if (team.filter(Boolean).length !== 3) {
    $('#results-count').textContent = ''; $('#results').innerHTML = '<div class="panel"><h3>Choose three owned characters to begin.</h3><p>Accounts with fewer than three distinct characters can still be inspected in Inventory.</p></div>'; return;
  }
  $('#results').setAttribute('aria-busy', 'true');
  $('#results').innerHTML = '<p class="helper">Calculating supported contributions…</p>';
  try {
    const response = await api('/api/recommendations', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(currentSetup())});
    if (requestId !== requestNumber) return;
    $('#results-count').textContent = `${response.results.length} ${account.kind === 'imported' ? 'owned' : 'sample'} candidates`;
    $('#analysis-context').textContent=`Core driver: ${response.context.driver_name}. Normal-attack triggers: ${response.context.normal_attacks===null?'unknown':response.context.normal_attacks?'yes':'no'}. Assumed Swirl element: ${response.context.swirl_element || 'none'}. ${response.coverage.owned_supported}/${response.coverage.owned_total} owned characters have researched profiles. Unranked candidates need more data.`;
    $('#assumption-details').innerHTML=`<p>${escape(response.mechanics_version)} · ${response.coverage.structured_profiles} limited profiles</p><ul>${response.assumptions.map(text=>`<li>${escape(text)}</li>`).join('')}</ul><p>Overall/defense/reaction points are heuristics. Damage compares the supported action model; omitted damage can change the order.</p><details><summary>Configured scoring rules</summary><p>${escape(response.scoring_version)}</p><pre>${escape(JSON.stringify(response.scoring_rules,null,2))}</pre></details>`;
    latestResults=response; resultPage=0; renderCandidates();
    explanations.setResults(response);
    workspace.setResults(response);
  } catch (error) { if (requestId === requestNumber) { $('#results').innerHTML = ''; showError(error); } }
  finally { if (requestId === requestNumber) $('#results').setAttribute('aria-busy', 'false'); }
}

function renderCandidates() {
  if(!latestResults) return;
  const query=$('#candidate-search').value.trim().toLowerCase();
  const visible=latestResults.results.filter(row=>(!$('#evaluated-only').checked || row.score!==null) && row.character.name.toLowerCase().includes(query));
  const pages=Math.max(1,Math.ceil(visible.length/RESULT_PAGE_SIZE)); resultPage=Math.min(resultPage,pages-1);
  $('#result-pagination').innerHTML=`<span role="status">${visible.length} matching · page ${resultPage+1} of ${pages}</span><button id="previous-result-page" class="text-button" ${resultPage===0?'disabled':''}>Previous candidates</button><button id="next-result-page" class="text-button" ${resultPage>=pages-1?'disabled':''}>Next candidates</button>`;
  $('#results').innerHTML = visible.slice(resultPage*RESULT_PAGE_SIZE,(resultPage+1)*RESULT_PAGE_SIZE).map((row, index) => {
    index=latestResults.results.indexOf(row);
      const c = row.character;
      return `<article class="result-card"><div class="result-main"><span class="rank">${row.score===null?'—':String(index + 1).padStart(2, '0')}</span>${avatar(c)}<div class="candidate-title"><h3>${escape(c.name)}</h3><span>${escape(c.element)} · Lv. ${c.level} · C${c.constellation}</span></div><div class="score"><strong>${row.score===null?'—':number(row.score,mode==='damage'?0:1)}</strong><span>${escape(row.score_label)}</span></div></div><div class="tags">${c.roles.map(role => `<span>${escape(role)}</span>`).join('') || '<span>Mechanics unknown</span>'}<span>${row.score===null?'Unranked':'Partial model'}</span><span>${escape(row.party_compatibility?.status||'Composition not assessed')}</span></div><p class="candidate-summary">${escape(row.benefits[0] || 'Insufficient implemented mechanics for this goal.')}</p><button class="text-button compare-candidate" data-compare="${escape(c.key)}" data-name="${escape(c.name)}" aria-pressed="false">Compare ${escape(c.name)}</button><button class="text-button formula-candidate" data-formula="${escape(c.key)}">Calculate party formulas</button>${[...team,c.key].includes('Xiangling')?`<button class="text-button" data-xiangling="${escape(c.key)}">Inspect Xiangling timeline</button>`:''}<button class="text-button" data-energy="${escape(c.key)}">Track rotation energy</button><button class="text-button explain-candidate" data-explain="${escape(c.key)}" data-name="${escape(c.name)}">Ask about ${escape(c.name)}</button><details class="candidate-reasoning" data-reasoning="${escape(c.key)}"><summary>View reasoning & limitations <span>+</span></summary><div class="reasoning-content"></div></details><div class="confidence">◌ &nbsp; ${escape(row.confidence)}${row.confidence_details?.gaps.length?`<ul class="confidence-reasons">${row.confidence_details.gaps.map(gap=>`<li>${escape(gap.message)}</li>`).join('')}</ul>`: '<p class="confidence-note">Researched quantities under assumed actions; full kit and rotation coverage remain partial.</p>'}</div></article>`;
    }).join('') || '<p class="helper">No candidates match this filter. Try a different search or show unranked candidates.</p>';
  $('#previous-result-page').addEventListener('click',()=>{resultPage--;renderCandidates();$('#previous-result-page').disabled?$('#next-result-page').focus():$('#previous-result-page').focus();});
  $('#next-result-page').addEventListener('click',()=>{resultPage++;renderCandidates();$('#next-result-page').disabled?$('#previous-result-page').focus():$('#next-result-page').focus();});
  workspace.refreshButtons();
}
$('#candidate-search').addEventListener('input',()=>{resultPage=0;renderCandidates();});
$('#evaluated-only').addEventListener('change',()=>{resultPage=0;renderCandidates();});
$('#results').addEventListener('toggle',event=>{
  const details=event.target;if(!details.classList?.contains('candidate-reasoning') || !details.open || details.dataset.loaded) return;
  const row=latestResults?.results.find(r=>r.character.key===details.dataset.reasoning);if(!row)return;
  details.querySelector('.reasoning-content').innerHTML=renderAnalysis(row)+`<h4>${account.kind==='imported'?'Exported build':'Synthetic build'}</h4>`+buildDetails(row.character);details.dataset.loaded='true';
},true);
function renderInventory() { if (account) renderInventoryCards(account, category, $('#inventory-search').value); }

function setView(view) {
  const names = {builder: ['Team Builder', 'Build around your team.', 'Choose your core three. Explore what your team could need next.'], inventory: ['Account Inventory', 'Know your roster.', 'Inspect your characters and their equipped inventory.'], mechanics: ['Data & Mechanics', 'Clarity before confidence.', 'Explore the pinned roster and its explicit coverage gaps.'], settings: ['Settings', 'Your workspace. Your PC.', 'Local account storage, with no API keys or subscriptions.']};
  if (!names[view]) view = 'builder';
  document.querySelectorAll('.nav-button').forEach(button => button.classList.toggle('active', button.dataset.view === view));
  Object.keys(names).forEach(key => $(`#${key}-view`).hidden = key !== view);
  $('#breadcrumb').textContent = names[view][0]; $('#page-title').textContent = names[view][1]; $('#page-subtitle').textContent = names[view][2];
}

$('#import-button').addEventListener('click', () => $('#import-file').click());
$('#import-file').addEventListener('change', async event => {
  const file = event.target.files[0]; if (!file) return;
  $('#error').hidden = true;
  if (file.size > 10 * 1024 * 1024) { showError(new Error('File exceeds the 10 MiB import limit.')); event.target.value = ''; return; }
  $('#import-button').disabled = true; $('#use-demo').disabled = true;
  $('#import-status').hidden = false; $('#import-status').textContent = 'Validating and storing your GOOD export locally…';
  try {
    const imported = await api('/api/import', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: file});
    applyAccount(imported); location.hash = 'inventory';
    $('#import-status').textContent = `Import complete · ${imported.character_count} characters · ${imported.weapon_count} weapons · ${imported.artifact_count} artifacts. ${imported.quarantined.length} invalid records preserved for inspection.`;
  } catch (error) { showError(error); $('#import-status').textContent = 'Import failed. Your previous account is unchanged.'; }
  finally { $('#import-button').disabled = false; $('#use-demo').disabled = false; event.target.value = ''; }
});
$('#use-demo').addEventListener('click', async () => { try { applyAccount(await api('/api/account/demo', {method: 'POST'})); $('#import-status').hidden = true; } catch (error) { showError(error); } });
document.querySelectorAll('.nav-button').forEach(button => button.addEventListener('click', () => { location.hash = button.dataset.view; }));
window.addEventListener('hashchange', () => setView(location.hash.slice(1)));
$('#search').addEventListener('input', renderPicker); $('#element').addEventListener('change', renderPicker);
$('#close-picker').addEventListener('click', () => $('#picker').close());
$('#reset').addEventListener('click', () => { workspace.clear(); teamConditions.restore({}); team = defaultTeam(); mode = 'synergy'; $('#driver').value=''; $('#swirl-element').value=''; $('#reference-hp').value='1'; $('#draconic-stacks').value='0'; $('#marechaussee-stacks').value='0'; $('#counter-charges').value='0'; $('#equipment-triggers').checked=false; $('#furina-fanfare').value='0'; $('#jean-particle-pickup').checked=false; renderModes(); renderSlots(); renderPreview(); location.hash = 'builder'; });
['reference-hp','draconic-stacks','marechaussee-stacks','counter-charges','equipment-triggers','furina-fanfare','jean-particle-pickup'].forEach(id=>$('#'+id).addEventListener('change',()=>{$('#scenario-preset').value='';renderPreview();}));
let fanfareTimer;
$('#furina-fanfare').addEventListener('input',()=>{
  clearTimeout(fanfareTimer);
  if(!$('#furina-fanfare').validity.valid){showError(new Error('Choose whole Fanfare points from 0 to 400.'));return;}
  fanfareTimer=setTimeout(()=>{$('#scenario-preset').value='';renderPreview();},250);
});
$('#driver').addEventListener('change',renderPreview); $('#swirl-element').addEventListener('change',renderPreview);
document.querySelectorAll('[data-category]').forEach(button => button.addEventListener('click', () => { category = button.dataset.category; document.querySelectorAll('[data-category]').forEach(b => b.classList.toggle('active', b === button)); renderInventory(); }));
$('#inventory-search').addEventListener('input', renderInventory);
renderModes(); setView(location.hash.slice(1));
try { applyAccount(await api('/api/account')); await renderDataExplorer(await api('/api/data'),characters.map(c=>c.key)); }
catch (error) { showError(error); $('#data-label').textContent = 'Account data unavailable'; }



$('#results').addEventListener('click',event=>{const button=event.target.closest('[data-formula]');if(button)openFormulaLab([...team,button.dataset.formula],true,latestResults?.results.find(row=>row.character.key===button.dataset.formula)?.context.driver||$('#driver').value||null);});



$('#results').addEventListener('click',event=>{const button=event.target.closest('[data-energy]');if(button)openEnergyLab([...team,button.dataset.energy],characters);});

document.addEventListener('click',event=>{const button=event.target.closest('[data-xiangling]');if(button)openXianglingLab(button.dataset.xiangling?[...team,button.dataset.xiangling]:['Xiangling']);});

document.addEventListener('click',event=>{if(event.target.closest('[data-party-timeline]'))openPartyTimeline().catch(error=>{document.querySelector('#scope-note').textContent=error.message;});});
