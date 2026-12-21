from enum import StrEnum
from typing import Literal,Annotated

from pydantic import BaseModel, ConfigDict, Field


class Mode(StrEnum):
    synergy = 'synergy'
    damage = 'damage'
    survivability = 'survivability'
    reaction = 'reaction'


class Character(BaseModel):
    model_config = ConfigDict(extra='forbid')
    key: str
    name: str
    element: str
    weapon_type: str
    level: int = Field(ge=1, le=100)
    constellation: int = Field(ge=0, le=6)
    talents: list[int]
    weapon: str
    weapon_level: int | None = Field(default=None, ge=1, le=90)
    refinement: int | None = Field(default=None, ge=1, le=5)
    artifacts: str
    roles: list[str]
    field: Literal['on', 'off', 'flex', 'unknown']
    caveat: str
    ascension: int | None = None
    equipment: dict | None = None
    metadata_status: str = 'sample'
    investment_kind: str = 'synthetic'
    stats: dict | None = None
    effective_talents: dict | None = None


class CombatConditions(BaseModel):
    model_config = ConfigDict(extra='forbid')
    hp_fraction: float = Field(default=1, ge=.01, le=1, allow_inf_nan=False)
    draconic_stacks: int = Field(default=0, ge=0, le=3, strict=True)
    marechaussee_stacks: int = Field(default=0, ge=0, le=3, strict=True)
    counter_charges: int = Field(default=0, ge=0, le=2, strict=True)
    equipment_triggers: bool = Field(default=False, strict=True)
    furina_fanfare: int = Field(default=0, ge=0, le=400, strict=True)
    jean_particle_pickup: bool = Field(default=False, strict=True)
    skirk_crossing_sources: list[Annotated[str,Field(min_length=1,max_length=120)]] = Field(default_factory=list,max_length=3)
    skirk_fourth_hit: bool = Field(default=False,strict=True)
    skirk_playstyle: Literal['on_field','burst_only'] = 'on_field'
    skirk_special_burst_used: bool = Field(default=False,strict=True)
    citlali_frozen_or_melt: bool = Field(default=False,strict=True)
    citlali_shield_active: bool = Field(default=False,strict=True)
    citlali_skill_cast: bool = Field(default=False,strict=True)
    scroll_reaction_elements: list[Literal['Pyro','Hydro','Cryo','Electro','Anemo','Geo','Dendro']] = Field(default_factory=list,max_length=3)
    scroll_nightsoul: bool = Field(default=False,strict=True)
    starcaller_shield_created: bool = Field(default=False,strict=True)
    vodyanitsa_horn_hit: bool = Field(default=False,strict=True)
    vodyanitsa_vortex_state: bool = Field(default=False,strict=True)


class PreviewRequest(BaseModel):
    model_config = ConfigDict(extra='forbid')
    team: list[str] = Field(min_length=3, max_length=3)
    mode: Mode = Mode.synergy
    driver: str | None = Field(default=None, max_length=120)
    swirl_element: Literal['Pyro','Hydro','Electro','Cryo'] | None = None
    conditions: CombatConditions = Field(default_factory=CombatConditions)


class FormulaBuildRequest(BaseModel):
    model_config = ConfigDict(extra='forbid')
    team: list[str] = Field(min_length=1, max_length=4)


class CompareRequest(PreviewRequest):
    candidates: list[str] = Field(min_length=2,max_length=3)


class SimulationDraftRequest(PreviewRequest):
    candidate: str = Field(max_length=120)


class ExplanationRequest(PreviewRequest):
    candidate: str = Field(max_length=120)
    other_candidate: str | None = Field(default=None,max_length=120)
    question: str = Field(min_length=1,max_length=600)
    provider: Literal['deterministic','ollama','openai'] = 'deterministic'
    cloud_consent: bool = Field(default=False,strict=True)
