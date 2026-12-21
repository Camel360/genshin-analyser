"""Versioned, validated project scoring configuration; never a universal tier list."""
import hashlib
from pydantic import BaseModel, ConfigDict, Field
from .catalog import ROOT

class ScoringRules(BaseModel):
    model_config=ConfigDict(extra='forbid',allow_inf_nan=False)
    overall_damage: float=Field(ge=0,le=10)
    overall_defense: float=Field(ge=0,le=10)
    overall_reaction: float=Field(ge=0,le=10)
    same_element_energy: float=Field(ge=0,le=100)
    field_conflict_penalty: float=Field(ge=0,le=100)
    reaction_gauge_points: float=Field(ge=0,le=100)
    useful_em_points: float=Field(ge=0,le=1)
    dendro_vaporize_retained: float=Field(ge=0,le=1)
    defense_healing_credit: float=Field(ge=0,le=1)

RAW=(ROOT/'data/mechanics/scoring.json').read_bytes()
RULES=ScoringRules.model_validate_json(RAW)
VERSION='scoring-'+hashlib.sha256(RAW).hexdigest()[:12]
