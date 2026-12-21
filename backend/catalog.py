import json
from pathlib import Path

from .models import Character

ROOT = Path(__file__).resolve().parent.parent
DATA_VERSION = 'synthetic-demo-v1'
GAME_DATA = json.loads((ROOT / 'data' / 'game' / 'catalog.json').read_text(encoding='utf-8'))
MANIFEST = GAME_DATA['manifest']


def metadata(kind: str, key: str) -> dict | None:
    return GAME_DATA[kind].get(key)


def load_characters() -> list[Character]:
    from .account import build_characters
    from .good import parse_good
    account=parse_good((ROOT/'data'/'sample_account_good.json').read_bytes())
    characters=build_characters(account)
    for c in characters: c.investment_kind='synthetic'
    return characters
