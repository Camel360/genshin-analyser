"""Strict GOOD core parsing; original records, extras and unknowns are preserved."""
import json
import math
from datetime import datetime, timezone
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StrictBool, StrictInt, StrictStr, ValidationError

from .catalog import GAME_DATA, MANIFEST, metadata

MAX_BYTES = 10 * 1024 * 1024
MAX_RECORDS = {'characters': 1000, 'weapons': 10000, 'artifacts': 20000}
ASC_MAX = [20, 40, 50, 60, 70, 80, 90]
TALENT_MAX = [1, 1, 2, 4, 6, 8, 10]
Integer = Annotated[StrictInt, Field(ge=0)]


class ImportErrorDetail(ValueError):
    pass


class Record(BaseModel):
    model_config = ConfigDict(extra='allow')


class Talent(Record):
    auto: Annotated[StrictInt, Field(ge=1, le=15)]
    skill: Annotated[StrictInt, Field(ge=1, le=15)]
    burst: Annotated[StrictInt, Field(ge=1, le=15)]


class GoodCharacter(Record):
    key: Annotated[StrictStr, Field(min_length=1, max_length=120)]
    level: Annotated[StrictInt, Field(ge=1, le=100)]
    ascension: Annotated[StrictInt, Field(ge=0, le=6)]
    constellation: Annotated[StrictInt, Field(ge=0, le=6)]
    talent: Talent


class GoodWeapon(Record):
    key: Annotated[StrictStr, Field(min_length=1, max_length=120)]
    level: Annotated[StrictInt, Field(ge=1, le=90)]
    ascension: Annotated[StrictInt, Field(ge=0, le=6)]
    refinement: Annotated[StrictInt, Field(ge=1, le=5)]
    location: Annotated[StrictStr, Field(max_length=120)]
    lock: StrictBool | None = None


class Substat(Record):
    key: Annotated[StrictStr, Field(max_length=120)]
    value: Annotated[float, Field(strict=True, ge=0, allow_inf_nan=False)]


class GoodArtifact(Record):
    setKey: Annotated[StrictStr, Field(min_length=1, max_length=120)]
    slotKey: Literal['flower', 'plume', 'sands', 'goblet', 'circlet']
    rarity: Annotated[StrictInt, Field(ge=1, le=5)]
    level: Annotated[StrictInt, Field(ge=0, le=20)]
    mainStatKey: Annotated[StrictStr, Field(min_length=1, max_length=120)]
    substats: list[Substat] = Field(max_length=4)
    location: Annotated[StrictStr, Field(max_length=120)]
    lock: StrictBool | None = None


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ImportErrorDetail('Duplicate JSON property names are not supported.')
        result[key] = value
    return result


def decode(raw: bytes):
    if len(raw) > MAX_BYTES:
        raise ImportErrorDetail('File exceeds the 10 MiB import limit.')
    def finite_float(value):
        parsed = float(value)
        if not math.isfinite(parsed):
            raise ImportErrorDetail('JSON must contain finite numbers.')
        return parsed
    def bounded_integer(value):
        if len(value.lstrip('-')) > 20:
            raise ImportErrorDetail('JSON integer exceeds the supported numeric size.')
        return int(value)
    try:
        document = json.loads(raw.decode('utf-8-sig'), object_pairs_hook=unique_object, parse_float=finite_float, parse_int=bounded_integer,
                          parse_constant=lambda _: (_ for _ in ()).throw(ImportErrorDetail('JSON must contain finite numbers.')))
        stack = [(document, 0)]
        while stack:
            value, depth = stack.pop()
            if depth > 64:
                raise ImportErrorDetail('JSON nesting exceeds the supported depth of 64.')
            if isinstance(value, dict): stack.extend((v, depth + 1) for v in value.values())
            elif isinstance(value, list): stack.extend((v, depth + 1) for v in value)
        return document
    except (UnicodeDecodeError, json.JSONDecodeError, RecursionError):
        raise ImportErrorDetail('Use a valid UTF-8 GOOD JSON file.') from None


def location_for(key):
    return 'Traveler' if key in {'Traveler' + e for e in ('Anemo', 'Geo', 'Electro', 'Dendro', 'Hydro', 'Pyro', 'Cryo')} else key


def parse_good(raw: bytes) -> dict:
    document = decode(raw)
    if not isinstance(document, dict) or document.get('format') != 'GOOD':
        raise ImportErrorDetail('Expected a GOOD object with format "GOOD".')
    version = document.get('version')
    if type(version) is not int or version not in (1, 2, 3):
        raise ImportErrorDetail('Supported GOOD versions are 1, 2 and 3.')
    if not isinstance(document.get('source'), str) or not document['source'].strip() or len(document['source']) > 200:
        raise ImportErrorDetail('GOOD source must be a nonempty string up to 200 characters.')
    # These versions share the inspected core fields; extension fields remain in raw records.
    warnings = []
    result = {'characters': [], 'weapons': [], 'artifacts': [], 'quarantined': [], 'warnings': warnings}
    models = {'characters': GoodCharacter, 'weapons': GoodWeapon, 'artifacts': GoodArtifact}
    for kind, model in models.items():
        records = document.get(kind, [])
        if kind not in document:
            warnings.append({'path': kind, 'message': 'Array omitted; this replacement account has no records in this category.'})
        if not isinstance(records, list):
            raise ImportErrorDetail(f'{kind} must be an array.')
        if len(records) > MAX_RECORDS[kind]:
            raise ImportErrorDetail(f'Too many {kind} records (limit {MAX_RECORDS[kind]}).')
        for index, raw_record in enumerate(records):
            path = f'{kind}[{index}]'
            try:
                parsed = model.model_validate(raw_record)
                row = parsed.model_dump()
                level, ascension = row.get('level'), row.get('ascension')
                if kind in ('characters', 'weapons'):
                    minimum = ASC_MAX[ascension - 1] if ascension else 1
                    if level < minimum or (level <= 90 and level > ASC_MAX[ascension]) or (level > 90 and ascension != 6):
                        raise ValueError('Level and ascension disagree; original record preserved.')
                if kind == 'characters':
                    if level > 90 and level not in (95, 100):
                        warnings.append({'path': path, 'message': 'Nonstandard level above 90 preserved; upstream rounds to 90/95/100.'})
                    if any(v > TALENT_MAX[ascension] for k, v in row['talent'].items() if k in ('auto', 'skill', 'burst')):
                        warnings.append({'path': path + '.talent', 'message': 'Talents exceed the upstream base-talent limit; preserved without clamping. Constellation talent bonuses are not added.'})
                if kind == 'artifacts':
                    if level > {1: 4, 2: 4, 3: 12, 4: 16, 5: 20}[row['rarity']]:
                        raise ValueError('Artifact level exceeds its rarity limit.')
                    allowed = {'flower': ['hp'], 'plume': ['atk'], 'sands': ['hp_', 'def_', 'atk_', 'eleMas', 'enerRech_'],
                               'goblet': ['hp_', 'def_', 'atk_', 'eleMas', 'physical_dmg_', 'anemo_dmg_', 'geo_dmg_', 'electro_dmg_', 'hydro_dmg_', 'pyro_dmg_', 'cryo_dmg_', 'dendro_dmg_'],
                               'circlet': ['hp_', 'def_', 'atk_', 'eleMas', 'critRate_', 'critDMG_', 'heal_']}
                    if row['mainStatKey'] in MANIFEST['main_stat_keys'] and row['mainStatKey'] not in allowed[row['slotKey']]:
                        raise ValueError('Main stat is not valid for this artifact slot.')
                key = row.get('key', row.get('setKey'))
                known = metadata(kind, key)
                row.update(id=path, raw=raw_record, name=known['name'] if known else key,
                           recognised=known is not None, metadata_status=known.get('metadata_status', 'matched') if known else 'unknown',
                           issues=[])
                if not known:
                    row['issues'].append('Metadata not found in pinned snapshot; original record retained.')
                if kind == 'artifacts':
                    if row['mainStatKey'] not in MANIFEST['main_stat_keys'] or any(s['key'] not in MANIFEST['substat_keys'] for s in row['substats']):
                        row['issues'].append('Unrecognised stat key preserved; no calculation performed.')
                    if known and row['rarity'] not in known['rarityList']:
                        row['issues'].append('Rarity is not listed for this artifact set in the metadata snapshot.')
                if kind == 'weapons' and known:
                    max_level = 70 if known['rarity'] in (1, 2) else 90
                    if level > max_level or (known['rarity'] in (1, 2) and ascension > 4):
                        raise ValueError('Weapon level/ascension exceeds its rarity limit.')
                result[kind].append(row)
            except (ValidationError, ValueError) as error:
                errors = [{'field': '.'.join(str(x) for x in e['loc']), 'message': e['msg']} for e in error.errors(include_input=False, include_url=False)] if isinstance(error, ValidationError) else [{'field': '', 'message': str(error)}]
                result['quarantined'].append({'path': path, 'kind': kind, 'raw': raw_record, 'errors': errors})
    counts = {}
    for row in result['characters']:
        counts[row['key']] = counts.get(row['key'], 0) + 1
    duplicates = {key for key, count in counts.items() if count > 1}
    if duplicates:
        kept = []
        for row in result['characters']:
            if row['key'] in duplicates:
                result['quarantined'].append({'path': row['id'], 'kind': 'characters', 'raw': row['raw'], 'errors': [{'field': 'key', 'message': 'Duplicate character key; all conflicting records quarantined.'}]})
            else: kept.append(row)
        result['characters'] = kept
    locations = {location_for(row['key']) for row in result['characters']}
    for kind in ('weapons', 'artifacts'):
        for row in result[kind]:
            if row['location'] and row['location'] not in locations:
                row['issues'].append('Equipped location has no imported character; kept as an orphan location.')
    if not sum(len(result[kind]) for kind in models):
        raise ImportErrorDetail('No usable character, weapon or artifact records. Existing account is unchanged.')
    result.update(kind='imported', format='GOOD', good_version=version, source=document['source'],
                  imported_at=datetime.now(timezone.utc).isoformat(), data_version=MANIFEST['data_version'],
                  game_version=MANIFEST['game_version'], raw_document=document,
                  summary={kind: {'total': len(document.get(kind, [])), 'accepted': len(result[kind]),
                                  'recognised': sum(row['recognised'] for row in result[kind]),
                                  'unknown': sum(not row['recognised'] for row in result[kind])} for kind in models})
    return result
