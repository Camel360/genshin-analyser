import assert from 'node:assert/strict';
import {readFile,writeFile} from 'node:fs/promises';
import {evaluate,syntheticBuild,syntheticEquipment,supportedKeys,conditionalDefinitions} from '../frontend/vendor/formula-library.mjs';
const manifest=JSON.parse(await readFile('data/mechanics/formula-library.json','utf8'));
const report={source_commit:manifest.commit,synthetic:true,character_checks:0,condition_checks:0,failures:[],independent_checks:[]};
for (const key of Object.keys(manifest.characters)) {
  for (const cons of [0,6]) {
    const row=evaluate([syntheticBuild(key,cons)]).rows[0];
    assert.equal(row.errors.length,0,key+' stat evaluation');
    assert.ok(row.formulas.every(f=>f.status==='unsupported'||Number.isFinite(f.value)),key+' base formulas');
    report.character_checks++;
  }
  for (const [name,def] of Object.entries(conditionalDefinitions[key]||{})) {
    const values=def.type==='bool'?[1]:def.type==='list'?def.list:[...new Set([def.min,def.max])];
    for (const value of values) {
      try {
        const row=evaluate([syntheticBuild(key,6)],{conditions:[{character:key,sheet:key,name,value}]}).rows[0];
        const bad=row.formulas.filter(f=>f.status==='unavailable').map(f=>f.name||f.type);
        if (row.errors.length||bad.length) report.failures.push({key,name,value,errors:row.errors,unavailable:bad});
      } catch(e) {report.failures.push({key,name,value,error:String(e.message)});}
      report.condition_checks++;
    }
  }
}
report.equipment_checks=0;
report.equipment_condition_checks=0;
for(const kind of ['weapon','artifact']) {
  const keys=supportedKeys[kind==='weapon'?'weapons':'artifacts'];
  for(const key of keys) {
    for(const r of kind==='weapon'?[1,5]:[1]) {
      const build=syntheticEquipment(key,kind,r);
      const row=evaluate([build]).rows[0];
      const bad=row.formulas.filter(f=>f.status==='unavailable').map(f=>f.name||f.type);
      if(row.errors.length||bad.length)report.failures.push({equipment:key,refinement:r,errors:row.errors,unavailable:bad});
      report.equipment_checks++;
    }
    for(const [name,def] of Object.entries(conditionalDefinitions[key]||{})) {
      const values=def.type==='bool'?[1]:def.type==='list'?def.list:[...new Set([def.min,def.max])];
      for(const value of values) {
        const build=syntheticEquipment(key,kind,5);
        try {
          const row=evaluate([build],{conditions:[{character:build.char.key,sheet:key,name,value}]}).rows[0];
          const bad=row.formulas.filter(f=>f.status==='unavailable').map(f=>f.name||f.type);
          if(row.errors.length||bad.length)report.failures.push({equipment:key,name,value,errors:row.errors,unavailable:bad});
        }catch(e){report.failures.push({equipment:key,name,value,error:String(e.message)});}
        report.equipment_condition_checks++;
      }
    }
  }
}
// Independent regression: same pinned stats plus explicitly stated damage formula.
const data=JSON.parse(await readFile('.tmp/synthetic-formula-inputs.json','utf8'));
const z=evaluate([data.builds.Zhongli.build]).rows[0];
assert.ok(Math.abs(z.formulas.find(f=>f.name==='burst').value-data.zhongli_burst)<1e-6);
report.independent_checks.push({name:'Zhongli ATK + HP burst, expected CRIT/DEF/RES',expected:data.zhongli_burst,actual:z.formulas.find(f=>f.name==='burst').value});
// A confirmed pickup at C2 affects both eligible teammates, once; C0 does not gain it.
for (const cons of [0,6]) {
  const party=[syntheticBuild('Jean',cons),syntheticBuild('Fischl')];
  const before=evaluate(party).rows;
  const after=evaluate(party,{conditions:[{character:'Jean',sheet:'Jean',name:'c2',value:1}]}).rows;
  after.forEach((r,i)=>assert.ok(Math.abs(r.stats.atkSPD_-before[i].stats.atkSPD_-(cons===6?.15:0))<1e-9));
}
report.independent_checks.push({name:'Jean C2 party attack speed scope and constellation gate',passed:true});
for(const refinement of [1,5]) {
  const party=[syntheticEquipment('PrototypeAmber','weapon',refinement),syntheticBuild('Jean')];
  const result=evaluate(party);
  result.rows.forEach(row=>{
    const heal=row.formulas.find(f=>f.sheet==='PrototypeAmber'&&f.type==='heal');
    const expected=row.stats.hp*(refinement===1?.04:.06);
    assert.ok(Math.abs(heal.value-expected)<1e-6,'Prototype Amber recipient HP and refinement');
  });
}
report.independent_checks.push({name:'Prototype Amber R1/R5 heals each recipient from their own HP',passed:true});
for(const [key,name,multi] of [['Xiangling','overloaded',2.75],['Fischl','superconduct',1.5],['Fischl','electrocharged',2],['Zhongli','shattered',3]]) {
  const row=evaluate([syntheticBuild(key)]).rows[0];
  const expected=1446.8535*multi*.9*(1+16*row.stats.eleMas/(2000+row.stats.eleMas));
  assert.ok(Math.abs(row.formulas.find(f=>f.name===name).value-expected)<1e-6,key+' current reaction coefficient and resistance');
}
report.independent_checks.push({name:'Current Overloaded/Superconduct/Shattered/EC one-event coefficients with enemy RES',passed:true});
report.level100_checks=0;
for(const key of Object.keys(manifest.characters)) {
  const build=syntheticBuild(key,6);build.char.level=100;
  const row=evaluate([build]).rows[0];
  assert.equal(row.errors.length,0,key+' level100 stats');
  assert.ok(row.formulas.every(f=>f.status==='unsupported'||Number.isFinite(f.value)),key+' level100 event formulas');
  report.level100_checks++;
}
assert.throws(()=>evaluate([syntheticBuild('Nahida')],{conditions:[{character:'Nahida',sheet:'Nahida',name:'a1Active',value:999}]}));
assert.throws(()=>evaluate([syntheticBuild('Nahida')],{conditions:[{character:'Nahida',sheet:'Bennett',name:'burst',value:1}]}));
await writeFile('docs/synthetic-formula-verification.json',JSON.stringify(report,null,2));
console.log(JSON.stringify({character_checks:report.character_checks,level100_checks:report.level100_checks,condition_checks:report.condition_checks,equipment_checks:report.equipment_checks,equipment_condition_checks:report.equipment_condition_checks,failure_count:report.failures.length,failures:report.failures.slice(0,8),independent_checks:report.independent_checks},null,2));
if (report.failures.length) process.exitCode=1;
