from collections import Counter

from .catalog import MANIFEST, load_characters, metadata
from .good import location_for
from .models import Character
from .mechanics import get_profile, roles_for
from .stats import baseline_stats, talent_level


def build_characters(account: dict) -> list[Character]:
    result = []
    for row in account['characters']:
        key = row['key']
        info = metadata('characters', key)
        location = location_for(key)
        weapons = [w for w in account['weapons'] if w['location'] == location]
        artifacts = [a for a in account['artifacts'] if a['location'] == location]
        issues = list(row['issues'])
        weapon = weapons[0] if len(weapons) == 1 else None
        if len(weapons) > 1: issues.append('Multiple weapons share this location; no weapon chosen automatically.')
        if weapon and info:
            weapon_info = metadata('weapons', weapon['key'])
            if weapon_info and weapon_info['weaponText'] != info['weaponText']:
                issues.append('Equipped weapon type conflicts with character metadata; record preserved.')
                weapon = None
        slots = Counter(a['slotKey'] for a in artifacts)
        conflicts = [slot for slot, count in slots.items() if count > 1]
        if conflicts: issues.append('Multiple artifacts share a slot: ' + ', '.join(conflicts) + '. No automatic choice made.')
        counts = Counter(a['name'] for a in artifacts if a['slotKey'] not in conflicts)
        label = ', '.join(f'{name} · {count} ' + ('piece' if count == 1 else 'pieces') for name, count in sorted(counts.items())) or 'No unambiguous equipped artifacts'
        profile = get_profile(key)
        character=Character(key=key, name=info['name'] if info else key, element=info['elementText'] if info else 'Unknown',
            weapon_type=info['weaponText'] if info else 'Unknown', level=row['level'], ascension=row['ascension'],
            constellation=row['constellation'], talents=[row['talent'][k] for k in ('auto', 'skill', 'burst')],
            weapon=weapon['name'] if weapon else ('Conflicting equipped weapons' if len(weapons) > 1 else 'No confirmed equipped weapon'),
            weapon_level=weapon['level'] if weapon else None, refinement=weapon['refinement'] if weapon else None,
            artifacts=label, roles=roles_for(profile,row['constellation'],row['ascension']), field=profile.field if profile else 'unknown',
            caveat='Limited researched base-kit model; read per-character limitations.' if profile else 'Combat mechanics are not implemented for this character.',
            equipment={'weapons': weapons, 'artifacts': artifacts, 'issues': issues},
            investment_kind='GOOD export', metadata_status=info.get('metadata_status', 'matched') if info else 'unknown')
        character.stats=baseline_stats(character)
        character.effective_talents={slot:{'level':talent_level(character,slot)[0],'note':talent_level(character,slot)[1]} for slot in ('auto','skill','burst')}
        result.append(character)
    return result


def account_view(account,characters=None):
    if account is None:
        chars = characters if characters is not None else load_characters()
        return {'kind': 'synthetic', 'imported_at': None, 'data_version': MANIFEST['data_version'],
            'game_version': None, 'character_count': len(chars), 'weapon_count': None, 'artifact_count': None,
            'characters': [c.model_dump() for c in chars], 'weapons': [], 'artifacts': [],
            'warnings': [], 'quarantined': [], 'summary': None, 'message': 'Synthetic sample account. No active import.'}
    chars = characters if characters is not None else build_characters(account)
    # Derive diagnostics at read time so existing saved imports gain the same reporting.
    import_issues = []
    for kind in ('characters', 'weapons', 'artifacts'):
        for row in account[kind]:
            import_issues.extend({'path': row['id'], 'message': issue} for issue in row['issues'])
    for character in chars:
        import_issues.extend({'path': 'equipment.' + character.key, 'message': issue}
                             for issue in character.equipment['issues'])
    import_issues = list({(issue['path'], issue['message']): issue for issue in import_issues}.values())
    return {key: value for key, value in account.items() if key not in ('raw_document', 'characters', 'quarantined')} | {
        'characters': [c.model_dump() for c in chars], 'character_count': len(chars),
        'weapon_count': len(account['weapons']), 'artifact_count': len(account['artifacts']),
        'quarantined': [{k: v for k, v in row.items() if k != 'raw'} for row in account['quarantined']],
        'import_issues': import_issues,
        'message': 'Local GOOD account. Account values are preserved; supported calculations remain partial reference estimates.'}
