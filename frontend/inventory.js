import {escape, avatar, api} from './ui.js';
import {number} from './analysis.js?v=0.12.0';
import {openFormulaLab} from './formula-lab.js?v=0.12.0';
const $ = selector => document.querySelector(selector);
const stats = {hp:'HP', hp_:'HP %', atk:'ATK', atk_:'ATK %', def:'DEF', def_:'DEF %', eleMas:'Elemental Mastery', enerRech_:'Energy Recharge %', critRate_:'CRIT Rate %', critDMG_:'CRIT DMG %', heal_:'Healing Bonus %', physical_dmg_:'Physical DMG %', pyro_dmg_:'Pyro DMG %', hydro_dmg_:'Hydro DMG %', cryo_dmg_:'Cryo DMG %', dendro_dmg_:'Dendro DMG %', electro_dmg_:'Electro DMG %', anemo_dmg_:'Anemo DMG %', geo_dmg_:'Geo DMG %'};
const statName = key => stats[key] || `${key} (unknown)`;
const issues = list => list?.length ? `<ul class="item-issues">${list.map(item => `<li>${escape(item)}</li>`).join('')}</ul>` : '';
const location = row => row.location ? `Equipped location: ${escape(row.location)}` : 'Unequipped';
let inventoryPage = 0;
let pageContext = '';
const PAGE_SIZE = 60;

function artifactDetails(a) {
  return `<p>${escape(a.name)} · ${escape(a.slotKey)} · ${a.rarity}★ · +${a.level}<br>Main stat: ${escape(statName(a.mainStatKey))}</p><div class="substats">${a.substats.map(stat => `<span>${escape(statName(stat.key))}: ${stat.value}</span>`).join('') || '<span>No exported substats</span>'}</div>${issues(a.issues)}`;
}

export function buildDetails(c) {
  let html = `<p>${escape(c.weapon)}${c.weapon_level ? ` · Lv. ${c.weapon_level} · R${c.refinement}` : ''}<br>${escape(c.artifacts)}<br>${c.investment_kind === 'GOOD export' ? 'Exported' : 'Displayed'} talent levels: ${c.talents.join(' / ')}${c.ascension !== null ? `<br>Ascension: ${c.ascension}` : ''}</p>`;
  if (c.equipment) {
    html += issues(c.equipment.issues);
    html += c.equipment.weapons.map(w => `<p>Weapon record: ${escape(w.name)} · Lv. ${w.level} · Asc. ${w.ascension} · R${w.refinement}</p>${issues(w.issues)}`).join('');
    html += c.equipment.artifacts.map(artifactDetails).join('');
    html += '<p class="helper">Exported talents are preserved. Supported C3/C5 upgrades are applied to base talents ≤10; values above 10 are treated as already effective with an ambiguity warning.</p>';
  }
  if (c.effective_talents) html+=`<p>Modeled effective talents: ${['auto','skill','burst'].map(slot=>c.effective_talents[slot].level).join(' / ')}</p>`;
  if (c.stats) {
    if (c.stats.complete) {
      const v=c.stats.values;
      html+=`<h4>Calculated baseline stats</h4><div class="stat-grid">${[['HP',v.hp],['ATK',v.atk],['DEF',v.def],['EM',v.em],['ER %',v.er*100],['CRIT Rate %',v.crit_rate*100],['CRIT DMG %',v.crit_damage*100]].map(([label,value])=>`<span>${label}<strong>${number(value,1)}</strong></span>`).join('')}</div>`;
    } else html+='<h4>Baseline stats incomplete</h4>'+issues(c.stats.unknown);
    html+=`<p class="helper">Known baseline components only; conditional/unlisted effects remain excluded. ${escape(c.stats.notes.join(' '))}</p>`;
  }
  return html;
}

export function renderImportSummary(account) {
  const target = $('#import-summary'); target.hidden = account.kind !== 'imported';
  if (target.hidden) { target.innerHTML = ''; return; }
  const list = [...account.warnings.map(w => `${w.path}: ${w.message}`), ...(account.import_issues || []).map(w => `${w.path}: ${w.message}`), ...account.quarantined.map(row => `${row.path}: ${row.errors.map(e => `${e.field}: ${e.message}`).join('; ')}`)];
  target.innerHTML = `<h3>Import summary · GOOD v${account.good_version}</h3><p>Source: ${escape(account.source)} · Imported ${escape(new Date(account.imported_at).toLocaleString())}<br>Metadata: ${escape(account.data_version)} · Account game version: unknown (GOOD does not supply it)</p><div class="summary-metrics">${Object.entries(account.summary).map(([kind, v]) => `<div><strong>${v.accepted}</strong><span>${kind} accepted / ${v.total} supplied</span><small>${v.recognised} recognised · ${v.unknown} unknown</small></div>`).join('')}</div><p>Quarantined records: ${account.quarantined.length}. Unknown and invalid originals are preserved in local storage.</p>${list.length ? `<details><summary>Import warnings & validation details (${list.length})</summary><ul>${list.map(text => `<li>${escape(text)}</li>`).join('')}</ul></details>` : '<p class="helper">No structural import warnings.</p>'}`;
}

export function renderInventoryCards(account, category, query) {
  const search = query.trim().toLowerCase();
  const context = `${account.imported_at || account.kind}|${category}|${search}`;
  if (context !== pageContext) { inventoryPage = 0; pageContext = context; }
  const rows = account[category].filter(row => JSON.stringify([row.name, row.key, row.setKey, row.element, row.location]).toLowerCase().includes(search));
  const pages = Math.max(1, Math.ceil(rows.length / PAGE_SIZE));
  inventoryPage = Math.min(inventoryPage, pages - 1);
  $('#inventory-count').textContent = `${rows.length} ${category}${account.kind === 'synthetic' ? ' · sample' : ' · owned'}`;
  $('#inventory-pagination').innerHTML = pages > 1 ? `<span>Page ${inventoryPage + 1} of ${pages} · ${PAGE_SIZE} items per page</span><button id="previous-page" class="text-button" ${inventoryPage === 0 ? 'disabled' : ''}>← Previous page</button><button id="next-page" class="text-button" ${inventoryPage === pages - 1 ? 'disabled' : ''}>Next page →</button>` : '';
  if (pages > 1) {
    $('#previous-page').addEventListener('click', () => { inventoryPage--; renderInventoryCards(account, category, query); });
    $('#next-page').addEventListener('click', () => { inventoryPage++; renderInventoryCards(account, category, query); });
  }
  $('#inventory').innerHTML = rows.slice(inventoryPage * PAGE_SIZE, (inventoryPage + 1) * PAGE_SIZE).map(row => {
    if (category === 'characters') return `<article class="inventory-card">${avatar(row)}<h3>${escape(row.name)}</h3><p>${escape(row.element)} · ${escape(row.weapon_type)} · Lv. ${row.level} · C${row.constellation}</p><details><summary>Inspect build +</summary>${buildDetails(row)}</details><small>${row.investment_kind === 'GOOD export' ? 'Owned · exported investment' : 'Synthetic build'} · ${row.roles.length ? 'limited researched mechanics' : 'mechanics unknown'}</small></article>`;
    if (category === 'weapons') return `<article class="inventory-card"><div class="eyebrow">${row.recognised ? 'WEAPON' : 'UNKNOWN WEAPON'}</div><h3>${escape(row.name)}</h3><p>Lv. ${row.level} · Ascension ${row.ascension} · R${row.refinement}<br>${location(row)}</p><small>${row.lock === null ? 'Lock flag not supplied' : row.lock ? 'Locked' : 'Unlocked'}</small>${issues(row.issues)}</article>`;
    return `<article class="inventory-card"><div class="eyebrow">${row.recognised ? 'ARTIFACT' : 'UNKNOWN SET'}</div>${artifactDetails(row)}<small>${location(row)}</small><details><summary>Additional exported fields +</summary><pre>${escape(JSON.stringify(Object.fromEntries(Object.entries(row.raw).filter(([k]) => !['setKey','slotKey','rarity','level','mainStatKey','substats','location'].includes(k))), null, 2))}</pre></details></article>`;
  }).join('') || '<div class="panel"><h3>No matching records.</h3><p>Try a different search. Demo equipment is shown as character build labels; full item records are available after importing GOOD.</p></div>';
}

export async function renderDataExplorer(data,initialOwnedKeys=null) {
  $('#mechanics-view').innerHTML = `<div class="panel"><button class="secondary" data-party-timeline>Explore shared party timeline</button><button class="secondary" data-xiangling="">Inspect Xiangling timeline</button><h2>Pinned game metadata</h2><p>${data.counts.characters} character/Traveler entries · ${data.counts.weapons} weapons · ${data.counts.artifacts} artifact sets</p><p>Snapshot: ${escape(data.data_version)} · Updated ${escape(new Date(data.updated_at).toLocaleDateString())}<br>${escape(data.coverage_note)}</p><p>Identities and source descriptions cover the pinned roster. ${data.formula_library.characters} executable conditional character formula sheets are available in the local calculator. ${data.profile_count} researched action profiles support the default reference ranking. Formula coverage and rotation coverage are separate. Mechanics version: ${escape(data.mechanics_version)}.</p><details><summary>Reviewed mechanic discrepancies +</summary>${data.mechanic_discrepancies.map(d=>`<p><strong>${escape(d.ability)}</strong><br>${escape(d.description)}<br>${escape(d.resolution)} <a href="${escape(d.source)}" target="_blank" rel="noreferrer">Research source ↗</a></p>`).join('') || '<p>No recorded discrepancies.</p>'}</details><details><summary>Source coverage mismatches +</summary><ul>${Object.entries(data.missing_metadata).map(([kind, keys]) => `<li>${kind}: ${escape(keys.join(', ') || 'no missing GOOD-key metadata')}</li>`).join('')}<li>Metadata with no matching GOOD key: ${escape(data.metadata_without_good_key.join(', '))}</li></ul><p>Unknown imported identifiers remain visible and are preserved. Snapshot coverage does not independently prove release status or complete current-game coverage.</p></details><p><a href="${data.sources.genshin_db.repository}/tree/${data.sources.genshin_db.commit}" target="_blank" rel="noreferrer">genshin-db source snapshot ↗</a> · <a href="${data.sources.good.repository}/tree/${data.sources.good.commit}/libs/gi/good" target="_blank" rel="noreferrer">GOOD schema snapshot ↗</a></p></div><div class="inventory-toolbar"><label class="sr-only" for="roster-search">Search metadata roster</label><input id="roster-search" type="search" placeholder="Search the metadata roster…"><label><input id="roster-owned" type="checkbox"> Owned only</label></div><div id="roster" class="inventory"></div><dialog id="metadata-dialog"><div class="dialog-heading"><h2>Character source descriptions</h2><button id="close-metadata" class="icon-button" aria-label="Close source descriptions">×</button></div><div id="metadata-content"></div></dialog>`;
  let ownedKeys = new Set(initialOwnedKeys || (await api('/api/account')).characters.map(c => c.key));
  function render() {
    const query = $('#roster-search').value.trim().toLowerCase();
    const rows = data.characters.filter(c => c.name.toLowerCase().includes(query) && (!$('#roster-owned').checked || ownedKeys.has(c.key)));
    $('#roster').innerHTML = rows.map(c => `<article class="inventory-card">${avatar(c)}<h3>${escape(c.name)}</h3><p>${escape(c.element)} · ${escape(c.weapon_type)} · ${c.rarity}★</p><small>Advanced mechanics: ${escape(c.advanced_mechanics)}</small><button class="text-button source-button" data-source-key="${escape(c.key)}">Read source descriptions ↗</button></article>`).join('') || '<p class="helper">No matching metadata.</p>';
    $('#roster').querySelectorAll('[data-source-key]').forEach(button => button.addEventListener('click', async () => {
      $('#metadata-content').innerHTML = '<p>Loading local source data…</p>'; $('#metadata-dialog').showModal();
      try {
        const record = await api('/api/data/characters/' + encodeURIComponent(button.dataset.sourceKey));
        const descriptions = [...Object.values(record.metadata.talents || {}), ...Object.values(record.metadata.constellations || {})].filter(v => v && typeof v === 'object' && v.name && v.description);
        const structured=record.profile?`<h4>Implemented structured abilities</h4>${record.profile.abilities.map(a=>`<div class="mechanic-ability"><strong>${escape(a.name)}</strong><p>Scope: ${escape(a.scope.replaceAll('_',' '))} · C${a.min_constellation}+ · Ascension ${a.min_ascension}+<br>${escape(a.trigger)}${a.duration===null?'':` · ${a.duration}s source duration`}</p></div>`).join('')}<p class="helper">${escape(record.profile.limitations.join(' '))}</p>`:'';
        const capability=record.structured_capabilities;
        const parameters=capability?`<details><summary>Structured source parameters and coverage</summary><p>External engine identity: ${escape(capability.engine_identity||'unmapped')}. ${escape(capability.execution_note)}</p><p>Unknown scopes, ICD and triggers below are not replaced with invented values. Researched reference effects are listed separately.</p><pre>${escape(JSON.stringify(capability,null,2))}</pre></details>`:'';
        $('#metadata-content').innerHTML = `<h3>${escape(record.metadata.name)}</h3><p>${escape(record.mechanics_status)}</p><button class="text-button" id="open-character-formulas">Calculate ${ownedKeys.has(button.dataset.sourceKey)?'equipped build':'synthetic source reference'} formulas ↗</button>${parameters}${structured}${descriptions.map(v => `<h4>${escape(v.name)}</h4><p class="source-text">${escape(v.description)}</p>`).join('') || '<p>Detailed source descriptions are missing for this entry.</p>'}`;
        $('#open-character-formulas').addEventListener('click',()=>openFormulaLab([button.dataset.sourceKey],ownedKeys.has(button.dataset.sourceKey)));
        if(ownedKeys.has(button.dataset.sourceKey)) {
          const fixtureButton=document.createElement('button');fixtureButton.className='text-button';fixtureButton.textContent='Try synthetic reference formulas ↗';
          fixtureButton.addEventListener('click',()=>openFormulaLab([button.dataset.sourceKey],false));
          $('#open-character-formulas').after(fixtureButton);
        }
      } catch (error) { $('#metadata-content').textContent = error.message; }
    }));
  }
  $('#roster-search').addEventListener('input', render);
  window.addEventListener('account-changed', event => { ownedKeys = new Set(event.detail); render(); });
  $('#roster-owned').addEventListener('change',render);
  $('#close-metadata').addEventListener('click', () => $('#metadata-dialog').close());
  render();
  try {
    const full=await api('/api/data/coverage');
    const report=document.createElement('div');report.className='panel';
    report.innerHTML=`<h3>Executable formulas and external engine coverage</h3><p><strong>Full kit and rotation acceptance: ${full.full_kit_coverage.fully_validated}/${full.full_kit_coverage.combat_identities} combat identities.</strong> Partial profiles and finite formula checks do not satisfy full-kit coverage.</p><p>${full.formula_library.characters} character formula sheets · ${full.formula_library.checked_characters} pass C0/C6 finite-value evaluation checks. ${escape(full.formula_library.note)}</p><p>${full.structured_characters} structured source records · ${full.reference_profiles} researched reference profiles. These are different coverage levels.</p><ul>${Object.entries(full.engine_validation).map(([kind,status])=>`<li>${escape(kind)}: ${status.accepted}/${status.tested} engine setups accepted</li>`).join('')}</ul><p>${escape(full.note)}</p><details><summary>Unmapped engine identities</summary><pre>${escape(JSON.stringify(full.unmapped,null,2))}</pre></details>`;
    $('#mechanics-view').append(report);
  }catch(error){const report=document.createElement('p');report.textContent='Engine coverage unavailable: '+error.message;$('#mechanics-view').append(report);}
}

