"""Typed, source-backed mechanics. Unknown capabilities never become zero facts."""
import json
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field
from .catalog import ROOT


class Source(BaseModel):
    name: str
    url: str
    game_version: str | None = None
    verified_on: str = '2026-10-12'
    status: Literal['reviewed', 'unknown'] = 'reviewed'


class Ability(BaseModel):
    model_config = ConfigDict(extra='forbid')
    id: str
    name: str
    kind: str
    scope: Literal['caster', 'active', 'recipient', 'party', 'party_others', 'enemy', 'matching_element']
    formula: str
    duration: float | None = None
    cooldown: float | None = None
    energy: float | None = None
    trigger: str
    min_constellation: int = 0
    min_ascension: int = 0
    snapshot: Literal['dynamic', 'snapshot', 'unknown'] = 'dynamic'
    limitations: list[str] = []
    source: Source


class DamageComponent(BaseModel):
    id: str
    talent: Literal['auto', 'skill', 'burst']
    params: dict[str, str]  # stat -> upstream talent parameter key
    kind: Literal['normal', 'charged', 'skill', 'burst']
    count: float = Field(ge=0)
    snapshot: bool = False
    needs_driver: bool = False
    needs_normals: bool = False
    needs_reactions: bool = False


class Application(BaseModel):
    id: str
    ability: str
    group: str
    gauge: float | None
    hits: int | None
    duration: float
    icd_hits: int | None
    icd_seconds: float | None
    trigger: str = 'ability hits'
    source: Source


class Profile(BaseModel):
    model_config = ConfigDict(extra='forbid')
    key: str
    field: Literal['on', 'off', 'flex']
    normal_driver: bool = True
    blocks_external_healing: bool = False
    abilities: list[Ability] = []
    damage: list[DamageComponent] = []
    applications: list[Application] = []
    talent_bonuses: list[dict] = []
    limitations: list[str] = []
    source: Source


DOCUMENT = json.loads((ROOT / 'data' / 'mechanics' / 'supports.json').read_text(encoding='utf-8'))
PROFILES = {key: Profile.model_validate(row) for key, row in DOCUMENT['profiles'].items()}
VERSION = DOCUMENT['version']


def get_profile(key):
    return PROFILES.get(key)


def roles_for(profile, constellation=6, ascension=6):
    if profile is None: return []
    kinds = {a.kind for a in profile.abilities if constellation>=a.min_constellation and ascension>=a.min_ascension}
    roles = []
    if profile.damage or 'damage' in kinds: roles.append('on-field damage' if profile.field == 'on' else 'off-field damage')
    for kind, label in [('buff', 'buffer'), ('debuff', 'debuffer'), ('heal', 'healer'), ('shield', 'shielder'),
                        ('mitigation', 'damage reduction'),
                        ('battery', 'battery'), ('control', 'crowd control'), ('interruption', 'interruption resistance')]:
        if kind in kinds: roles.append(label)
    if profile.applications: roles.append('elemental applicator')
    return roles
