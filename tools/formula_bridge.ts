/** Local, stateless interface to the pinned MIT formula library. No network or simulation. */
import { genshinCalculatorWithEntries, own, ownBuff, enemyDebuff,
  charData, weaponData, artifactsData, teamData, withMember,
  pandoContextEntries, conditionalEntries, conditionals } from '../.tmp/formula-source/libs/gi/formula/src/index'
import { allCharacterKeys, allWeaponKeys, allArtifactSetKeys } from '../.tmp/formula-source/libs/gi/consts/src/index'
import { allStats } from '../.tmp/formula-source/libs/gi/stats/src/index'
import specialGaps from '../data/mechanics/special-sheet-gaps.json'

export const sourceCommit = '05c370688e1acb500e7eb92e1c737d48150ab595'
export const supportedKeys = { characters: [...allCharacterKeys], weapons: [...allWeaponKeys], artifacts: [...allArtifactSetKeys] }
export const conditionalDefinitions = conditionals
export const unsupportedSharedReactions = ['lunarcharged','lunarbloom','lunarcrystallize','stellarconduct','stellarswirl']

export function evaluate(party: any[], options: any = {}) {
  if (!Array.isArray(party) || party.length < 1 || party.length > 4) throw new Error('Choose one to four owned builds.')
  if (new Set(party.map(p => p.char.key)).size !== party.length) throw new Error('Duplicate character.')
  for (const p of party) {
    if (!supportedKeys.characters.includes(p.char.key)) throw new Error('Character formula unavailable: ' + p.char.key)
    if (!supportedKeys.weapons.includes(p.weapon.key)) throw new Error('Weapon formula unavailable: ' + p.weapon.key)
    if (p.artifacts.some((a: any) => !supportedKeys.artifacts.includes(a.set))) throw new Error('Artifact formula unavailable.')
  }
  const members = party.map((_, i) => String(i))
  const active = String(Math.max(0, party.findIndex(p => p.char.key === options.active_key)))
  const extras: any[] = [
    ...teamData(members as any),
    ...pandoContextEntries({ memberKeys: members as any, activeMember: active,
      travelerSrcs: members.filter((_, i) => party[i].char.key.startsWith('Traveler')) as any,
      unlockedTravelers: party.map(p => p.char.key).filter(k => k.startsWith('Traveler')) as any }),
    ...party.flatMap((p, i) => withMember(String(i) as any,
      ...charData(p.char), ...weaponData(p.weapon), ...artifactsData(p.artifacts))),
    enemyDebuff.common.lvl.add(90), enemyDebuff.common.preRes.add(.1),
    enemyDebuff.reaction.amp.add(''), enemyDebuff.reaction.cata.add(''), ownBuff.common.critMode.add('avg'),
  ]
  const selections = options.conditions || []
  if (!Array.isArray(selections) || selections.length > 128) throw new Error('Too many conditions.')
  for (const c of selections) {
    const index = party.findIndex(p => p.char.key === c.character)
    if (index < 0) throw new Error('Condition source is outside the party.')
    const p = party[index]
    if (![p.char.key, p.weapon.key, ...p.artifacts.map((a:any) => a.set)].includes(c.sheet)) throw new Error('Condition sheet is not equipped.')
    const def = (conditionals as any)[c.sheet]?.[c.name]
    if (!def) throw new Error('Unknown source condition.')
    let val = c.value
    if (def.type === 'bool' && ![0,1].includes(val)) throw new Error('Boolean condition must be 0 or 1.')
    if (def.type === 'num' && (!Number.isFinite(val) || val < def.min || val > def.max || def.int_only && !Number.isInteger(val))) throw new Error('Condition is outside its researched range.')
    if (def.type === 'list' && val !== '' && !def.list.includes(val)) throw new Error('Unknown condition selection.')
    // Pando list states are one-based numeric subscripts; zero means unset.
    // See game-opt/engine/src/tag.ts createAllListConditionals.
    if (def.type === 'list') val = val === '' ? 0 : def.list.indexOf(val) + 1
    // State belongs to the caster; library formulas determine eligible beneficiaries.
    for (const dst of [null, ...members]) extras.push(conditionalEntries(c.sheet, String(index), dst as any)(c.name, val))
  }
  const calc = genshinCalculatorWithEntries(extras.flat())
  const rows = party.map((p, i) => {
    const member = calc.withTag({src: String(i) as any})
    const stats: any = {}, errors: string[] = []
    for (const key of ['hp','atk','def','eleMas','enerRech_','critRate_','critDMG_','heal_','incHeal_','atkSPD_']) {
      const query = (own.final as any)[key]
      if (!query) continue
      try { const val = member.compute(query).val; if (typeof val === 'number' && Number.isFinite(val)) stats[key] = val; else errors.push(key + ': unavailable') }
      catch { errors.push(key + ': unavailable') }
    }
    const formulas = member.listFormulas(own.listing.formulas).map((read:any) => {
      const needsSpecial = (specialGaps.formulas as any)[read.tag.sheet]?.includes(read.tag.name) ||
        read.tag.sheet === 'Nefer' && read.tag.name === 'skill_nefer2Dmg' && p.char.constellation >= 6
      if (read.tag.q === 'dmg' && needsSpecial)
        return {name:read.tag.name,sheet:read.tag.sheet,type:'special direct',value:null,status:'unsupported',note:'This source port uses ordinary damage for a special-reaction hit. Use the KQM Lunar/Stellar calculator with confirmed scaling and distinct bonus classes.'}
      if (read.tag.sheet === 'static' && unsupportedSharedReactions.includes(read.tag.name))
        return {name:read.tag.name,sheet:read.tag.sheet,type:read.tag.q,value:null,status:'unsupported',note:'Use the KQM Lunar/Stellar calculator with confirmed contributors and modifiers. Port placeholders are not treated as combat results.'}
      if (read.tag.sheet === 'PrototypeAmber' && read.tag.q === 'heal') {
        const casters = party.map((p,index)=>({p,index})).filter(c=>c.p.weapon.key==='PrototypeAmber')
        if(casters.length!==1) return {name:read.tag.name,sheet:'PrototypeAmber',type:'heal',value:null,status:'unsupported',note:'Multiple Prototype Amber regeneration effects overwrite; activation order is unknown.'}
        const caster=casters[0]
        const healBonus=calc.withTag({src:String(caster.index) as any}).compute(own.final.heal_).val as number
        const ratio=[0,.04,.045,.05,.055,.06][caster.p.weapon.refinement]
        const value=stats.hp*ratio*(1+healBonus+stats.incHeal_)
        return {name:'Prototype Amber potential heal per tick to '+p.char.key,sheet:'PrototypeAmber',type:'heal',value:Number.isFinite(value)?value:null,status:Number.isFinite(value)?'calculated':'unavailable',
          note:'Recipient max HP; one regeneration tick if the weapon passive is triggered. Not effective healing or automatically active.'}
      }
      try {
        const result = member.compute(read.tag.q === 'heal' ? read.withTag({dst:String(i)}) : read)
        const value = result.val
        if (typeof value !== 'number' || !Number.isFinite(value)) throw new Error('Unavailable formula value')
        return { name: read.tag.name, sheet: read.tag.sheet, type: read.tag.q,
          value, element: result.meta.tag?.ele || null, move: result.meta.tag?.move || null,
          conditions: result.meta.conds || {}, status: 'calculated' }
      } catch { return {name:read.tag.name, sheet:read.tag.sheet, type:read.tag.q, value:null, status:'unavailable'} }
    })
    return {key:p.char.key, stats, formulas, errors}
  })
  return {source_commit:sourceCommit, active_key:party[Number(active)].char.key, conditions:selections, rows,
    classification:'Conditional per-hit/stat calculation, not a rotation, aura timeline or team DPS simulation.'}
}

export function syntheticBuild(key: string, constellation = 0) {
  const data: any = (allStats.char.data as any)[key.startsWith('Traveler') ? 'Traveler' : key]
  if (!data) throw new Error('Missing source build data: ' + key)
  const weapon: any = {sword:'DullBlade', claymore:'WasterGreatsword', polearm:'BeginnersProtector', bow:'HuntersBow', catalyst:'ApprenticesNotes'}
  return {char:{key, level:90, ascension:6, constellation, talent:{auto:9,skill:9,burst:9}},
    weapon:{key:weapon[data.weaponType],level:1,ascension:0,refinement:1}, artifacts:[]}
}

export function syntheticEquipment(key: string, kind: string, refinement = 1) {
  if (kind === 'artifact') {
    const build = syntheticBuild('Bennett',6)
    build.artifacts = Array.from({length:4},()=>({set:key,stats:[]}))
    return build
  }
  const info: any = (allStats.weapon.data as any)[key]
  const characters:any = {sword:'Bennett',claymore:'Beidou',polearm:'Xiangling',bow:'Fischl',catalyst:'Sucrose'}
  const build = syntheticBuild(characters[info.weaponType],6)
  build.weapon = {key,level:info.rarity<3?70:90,ascension:info.rarity<3?4:6,refinement}
  return build
}
