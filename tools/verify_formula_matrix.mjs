/** Synthetic evaluation matrix. This is not independent combat certification. */
import {readFile,writeFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import {evaluate,syntheticBuild,syntheticEquipment,supportedKeys,conditionalDefinitions} from '../frontend/vendor/formula-library.mjs';
const manifest=JSON.parse(await readFile('data/mechanics/formula-library.json','utf8'));
const bundleHash=createHash('sha256').update(await readFile('frontend/vendor/formula-library.mjs')).digest('hex');
if(bundleHash!==manifest.bundle_sha256)throw new Error('Formula bundle differs from the pinned manifest.');
const report={source_commit:manifest.commit,bundle_sha256:bundleHash,synthetic:true,classification:'Evaluation coverage; semantic correctness and automatic activation unverified',checks:0,failures:[],characters:{},weapons:{},artifacts:{}};
function check(build,conditions=[],label='') {
  report.checks++;
  try {
    const row=evaluate([build],{conditions}).rows[0];
    const bad=row.formulas.filter(f=>f.status==='unavailable'||f.status==='calculated'&&!Number.isFinite(f.value));
    if(row.errors.length||bad.length) report.failures.push({label,errors:row.errors,formulas:bad.map(f=>f.name)});
    return row;
  }catch(error){report.failures.push({label,error:error.message});return null;}
}
function states(key) {
  return Object.entries(conditionalDefinitions[key]||{}).flatMap(([name,d])=>
    (d.type==='bool'?[0,1]:d.type==='list'?['',...d.list]:[...new Set([d.min,d.max])]).map(value=>({sheet:key,name,value})));
}
for(const key of Object.keys(manifest.characters)) {
  const start=report.checks,unsupported=new Set();
  for(let constellation=0;constellation<=6;constellation++) {
    for(let talent=1;talent<=10;talent++) {
      const build=syntheticBuild(key,constellation);build.char.talent={auto:talent,skill:talent,burst:talent};
      const row=check(build,[],`${key}/C${constellation}/T${talent}`);
      row?.formulas.filter(f=>f.status==='unsupported').forEach(f=>unsupported.add(f.name));
    }
    for(const state of states(key))check(syntheticBuild(key,constellation),[{character:key,...state}],`${key}/C${constellation}/${state.name}/${state.value}`);
  }
  report.characters[key]={evaluation_checks:report.checks-start,constellations:[0,1,2,3,4,5,6],base_talent_levels:[1,2,3,4,5,6,7,8,9,10],unsupported_formulas:[...unsupported],independent_combat_validation:'outstanding',automatic_ranking_coverage:'partial reference profiles only'};
}
console.log(`Character matrix: ${report.checks} checks; ${report.failures.length} failures`);
for(const key of supportedKeys.weapons) {
  const start=report.checks;
  for(let refinement=1;refinement<=5;refinement++) {
    const build=syntheticEquipment(key,'weapon',refinement);
    check(build,[],`${key}/R${refinement}`);
    for(const state of states(key))check(build,[{character:build.char.key,...state}],`${key}/R${refinement}/${state.name}/${state.value}`);
  }
  report.weapons[key]={evaluation_checks:report.checks-start,refinements:[1,2,3,4,5],independent_passive_validation:'outstanding',automatic_activation:'outstanding'};
}
for(const key of supportedKeys.artifacts) {
  const start=report.checks;
  for(const pieces of [1,2,3,4]) {
    const build=syntheticEquipment(key,'artifact');build.artifacts=build.artifacts.slice(0,pieces);
    check(build,[],`${key}/${pieces}pc`);
    for(const state of states(key))check(build,[{character:build.char.key,...state}],`${key}/${pieces}pc/${state.name}/${state.value}`);
  }
  report.artifacts[key]={evaluation_checks:report.checks-start,pieces:[1,2,3,4],independent_effect_validation:'outstanding',automatic_activation:'outstanding'};
}
await writeFile('docs/formula-matrix-verification.json',JSON.stringify(report,null,2));
console.log(JSON.stringify({checks:report.checks,characters:Object.keys(report.characters).length,weapons:Object.keys(report.weapons).length,artifacts:Object.keys(report.artifacts).length,failures:report.failures.length,examples:report.failures.slice(0,8)},null,2));
if(report.failures.length)process.exitCode=1;
