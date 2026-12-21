"""Explain confidence in the selected goal, separately from general kit coverage."""
from .models import Mode


def assess(candidate, profile, core, stats, mode, score, context, comparison, personal, reaction, defense, effects):
    gaps = []
    def gap(kind, text):
        gaps.append({'kind': kind, 'message': text})
    if not profile:
        gap('mechanics', f'{candidate.name} has no researched reference action profile for this ranking. The separate calculator exposes available conditional per-hit formulas.')
    if not stats[candidate.key]['complete']:
        for text in stats[candidate.key]['unknown']:
            gap('build', f'{candidate.name}: {text}')
    if score is None:
        gap('goal', 'The selected goal cannot be scored from the implemented mechanics and available build data.')
    if mode in (Mode.damage, Mode.synergy):
        for row in comparison:
            if row['delta'] is None:
                gap('core', f"{row['name']}: direct-damage change is unavailable; its contribution is omitted.")
        if personal['total'] is None:
            gap('damage', f'{candidate.name}: personal direct damage is unavailable or excluded by this setup.')
        if context['normal_attacks'] is None:
            gap('trigger', f"{context['driver_name']}: normal-attack trigger behavior has no researched driver model.")
        for text in personal.get('missing',[]) + [text for row in comparison for text in row.get('missing',[])]:
            if text.startswith('Shared charge ordering unknown:') and not any(item['message']==text for item in gaps):
                gap('shared_stacks',text)
    if mode in (Mode.reaction, Mode.synergy):
        for source in reaction['sources']:
            if source['applications'] is None:
                gap('application', f"{source['name']}: applications are unknown for the current trigger/ICD model.")
        # Fischl C6 adds coordinated hits to the otherwise known Oz stream.
        if candidate.key == 'Fischl' and candidate.constellation >= 6 and context['normal_attacks'] is None:
            gap('trigger', 'Fischl C6 coordinated hits are omitted because normal-attack triggers are unknown.')
        for effect in effects:
            if effect['stat'] == 'em' and effect['magnitude'] is None:
                gap('buff', f"{effect['name']}: EM-sharing magnitude is unknown; no buff points are credited.")
    if mode in (Mode.survivability, Mode.synergy):
        for text in defense.get('unknown', []):
            gap('defense', text)
    kinds = {item['kind'] for item in gaps}
    if 'mechanics' in kinds: label = 'Low · character mechanics not implemented'
    elif 'build' in kinds: label = 'Low · incomplete equipped build'
    elif 'core' in kinds: label = 'Low · incomplete core damage model'
    elif gaps: label = 'Low · selected-goal calculation gaps'
    else:
        goal = {Mode.reaction:'reaction', Mode.damage:'direct-damage', Mode.survivability:'defensive', Mode.synergy:'overall'}[mode]
        label = f'Limited · partial {goal} model'
    return {'label': label, 'level': 'low' if gaps else 'limited', 'gaps': gaps,
            'note': 'Confidence describes this goal under assumed actions. Complete baseline equipment does not mean a complete kit, rotation, weapon-passive or artifact-effect model.'}
