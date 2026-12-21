"""Synthetic-only evaluation benchmark; does not open any account database."""
import json
from pathlib import Path
import statistics
import sys
import time
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from backend.catalog import load_characters
from backend.models import Mode
from backend.recommendations import recommend

if __name__=='__main__':
    roster=load_characters()
    roster += [roster[3].model_copy(update={'key':f'SyntheticUnknown{i}','name':f'Synthetic unknown {i}','roles':[]}) for i in range(116)]
    runs=[]
    for _ in range(5):
        start=time.perf_counter(); result=recommend(roster[:3],roster,Mode.synergy); runs.append(time.perf_counter()-start)
    print(json.dumps(dict(synthetic_characters=len(roster),candidates=len(result['results']),runs_seconds=runs,
        median_seconds=statistics.median(runs),note='Synthetic unprofiled roster expansion; not a live-account or full simulation benchmark.')))
