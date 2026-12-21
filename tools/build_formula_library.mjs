import {build} from '../.tmp/formula-build/node_modules/esbuild/lib/main.js';
import {readFile, writeFile, mkdir, copyFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import {dirname} from 'node:path';
const patches=JSON.parse(await readFile('tools/formula-patches.json','utf8'));
const reactionLevels=JSON.parse(await readFile('data/game/reaction-extended.json','utf8'));
const patchPlugin={name:'reviewed-math-fixes',setup(build){
  build.onLoad({filter:/(game-opt[\\/]engine[\\/]src[\\/]tag|gi[\\/]formula[\\/]src[\\/]data[\\/]common[\\/](reaction|prep)|gi[\\/]formula[\\/]src[\\/]data[\\/]weapon[\\/]PrototypeAmber)\.ts$/},async args=>{
    let source=await readFile(args.path,'utf8');
    const path=args.path.replaceAll('\\','/');
    const key=Object.keys(patches).find(k=>path.endsWith(k));
    for(const [before,after] of patches[key].replacements){
      if(!source.includes(before))throw new Error('Patch no longer matches pinned source.');
      source=source.replace(before,after);
    }
    if(key.endsWith('reaction.ts')) {
      const match=source.match(/const transLvlMultis = \[[\s\S]*?\n\]/);
      if(!match)throw new Error('Reaction level source pattern changed.');
      source=source.replace(match[0],'const transLvlMultis = [Number.NaN,'+reactionLevels.level_multipliers.slice(1).join(',')+']');
    }
    return {contents:source,loader:'ts',resolveDir:dirname(args.path)};
  });
}};
const aliases={};
for (const name of ['gi/formula','gi/stats','gi/consts','common/util','pando/engine','game-opt/engine','game-opt/formula'])
  aliases['@genshin-optimizer/'+name]='./.tmp/formula-source/libs/'+name+'/src/index.ts';
await mkdir('frontend/vendor',{recursive:true});
await build({entryPoints:['tools/formula_bridge.ts'],bundle:true,format:'esm',platform:'browser',target:'es2022',
  define:{'process.env.NODE_ENV':'"production"','process.env.NX_SHOW_DEV_COMPONENTS':'"false"'},
  plugins:[patchPlugin],nodePaths:['.tmp/formula-build/node_modules'],alias:aliases,outfile:'frontend/vendor/formula-library.mjs',minify:true,legalComments:'linked'});
await copyFile('.tmp/formula-source/LICENSE','frontend/vendor/genshin-optimizer-LICENSE.txt');
const payload=await readFile('frontend/vendor/formula-library.mjs');
const origin=JSON.parse(await readFile('.tmp/formula-source/source-manifest.json','utf8'));
const mod=await import('../frontend/vendor/formula-library.mjs');
const catalog=JSON.parse(await readFile('data/game/catalog.json','utf8'));
const manifest={...origin,bundle_sha256:createHash('sha256').update(payload).digest('hex'),
  license_sha256:createHash('sha256').update(await readFile('frontend/vendor/genshin-optimizer-LICENSE.txt')).digest('hex'),
  bridge_sha256:createHash('sha256').update(await readFile('tools/formula_bridge.ts')).digest('hex'),
  patches,patches_sha256:createHash('sha256').update(await readFile('tools/formula-patches.json')).digest('hex'),
  reaction_extension_sha256:createHash('sha256').update(await readFile('data/game/reaction-extended.json')).digest('hex'),
  special_gaps_sha256:createHash('sha256').update(await readFile('data/mechanics/special-sheet-gaps.json')).digest('hex'),
  build_tool:'esbuild 0.28.2',characters:{},missing_characters:[],verified_on:'2026-10-12'};
for (const key of Object.keys(catalog.characters)) {
  if (!mod.supportedKeys.characters.includes(key)) {manifest.missing_characters.push(key);continue;}
  const checks=[];
  for (const cons of [0,6]) {
    try {
      const result=mod.evaluate([mod.syntheticBuild(key,cons)]).rows[0];
      checks.push({constellation:cons,formula_count:result.formulas.length,
        unavailable:result.formulas.filter(f=>f.status==='unavailable').map(f=>f.name),unsupported_shared:result.formulas.filter(f=>f.status==='unsupported').map(f=>f.name),stat_errors:result.errors});
    } catch(e) {checks.push({constellation:cons,error:String(e.message)});}
  }
  manifest.characters[key]={checks,condition_count:Object.keys(mod.conditionalDefinitions[key]||{}).length,
    source_url:`https://github.com/frzyc/genshin-optimizer/blob/${origin.commit}/libs/gi/formula/src/data/char/${key}.ts`};
}
manifest.note='C0/C6 finite-value checks exercise library evaluation, not independent validation of every formula or a full temporal combat model.';
await writeFile('data/mechanics/formula-library.json',JSON.stringify(manifest,null,2));
console.log(JSON.stringify({bytes:payload.length,characters:Object.keys(manifest.characters).length,missing:manifest.missing_characters,
  failed:Object.entries(manifest.characters).filter(([k,v])=>v.checks.some(c=>c.error||c.unavailable.length||c.stat_errors.length)).map(([k,v])=>({key:k,checks:v.checks}))},null,2));
