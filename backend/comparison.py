"""Comparable quantities with explicit unknowns and driver/coverage differences."""
def compare_rows(response,keys):
    by_key={row['character']['key']:row for row in response['results']}
    selected=[by_key[key] for key in keys]
    warnings=['Partial models can bias comparisons; reaction references are not simulated team totals.']
    if len({r['context']['driver'] for r in selected})>1:
        warnings.append('Auto uses different drivers for these candidates. Lock a core driver for a controlled comparison.')
    if len({r['damage_estimate']['coverage'] for r in selected})>1:
        warnings.append('Core action coverage differs. Damage estimates cover different amounts of the team.')
    metrics=[('direct_gain','Partial direct damage gain',lambda r:r['damage_estimate']['gain']),
        ('personal','Modeled personal direct damage',lambda r:r['damage_estimate']['personal']),
        ('core_change','Supported core damage change',lambda r:sum(c['delta'] for c in r['damage_estimate']['core_comparison'] if c['delta'] is not None) if r['damage_estimate']['coverage'] else None),
        ('defense','Defensive heuristic points',lambda r:r['defense']['increment_score']),
        ('shield','Shield absorption',lambda r:r['defense']['shield']),('healing','Potential healing',lambda r:r['defense']['healing']),
        ('reaction','Application synergy points',lambda r:r['contributions']['reaction_opportunities'])]
    rows=[]
    for key,label,get in metrics:
        values=[get(row) for row in selected]; reference=values[0]
        rows.append(dict(key=key,label=label,values=values,
            delta_from_first=[round(v-reference,1) if v is not None and reference is not None else None for v in values]))
    return dict(team=response['team'],mode=response['mode'],conditions=response['conditions'],mechanics_version=response['mechanics_version'],data_version=response['data_version'],
        candidates=selected,metrics=rows,warnings=warnings,classification='partial model comparison; no overall optimality claim')
