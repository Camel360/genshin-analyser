"""Sourced composition constraints precede comparison of incomplete action totals."""
import json
from .catalog import ROOT

DOCUMENT = json.loads((ROOT/'data/mechanics/party-requirements.json').read_text(encoding='utf-8'))


def driver_info(key):
    return DOCUMENT['drivers'].get(key)


def assess_party(core, candidate, driver):
    from .mechanics import get_profile
    findings=[]
    by_key={c.key:c for c in core}
    for rule in DOCUMENT['rules']:
        owner=by_key.get(rule['core_character'])
        if owner is None or (owner.ascension or 0)<rule['min_ascension']: continue
        if rule['id']=='lunar_bloom_pyro' and not any(c.element=='Hydro' for c in core): continue
        if rule.get('required_elements'):
            if any(c.element not in rule['required_elements'] for c in core): continue
            applies=candidate.element not in rule['required_elements']
        else: applies=candidate.element in rule['candidate_elements']
        if applies:
            finding={k:rule[k] for k in ('id','category','priority','message','source')}
            if rule['id']=='lunar_bloom_pyro':
                profile=get_profile(candidate.key)
                sustained=bool(profile and any(a.duration>0 and (a.hits is None or a.hits>1) for a in profile.applications))
                if not sustained:
                    finding['category']='rotation_tradeoff';finding['priority']=1
                    finding['message']='Pyro needs an explicit application schedule. Setup-only Pyro before Hydro/Dendro can be restored; sustained aura interference is not inferred from element alone.'
            findings.append(finding)
    candidate_driver=driver_info(candidate.key)
    profile=get_profile(candidate.key)
    if (candidate_driver and candidate_driver['field']=='on' or profile and profile.field=='on') and candidate.key!=driver:
        findings.append({'id':'field_competition','category':'rotation_tradeoff','priority':1,
            'message':'This character requires a separate on-field damage window. The chosen driver is retained; a burst-only or split rotation must be explicitly planned.',
            'source':profile.source.url if profile else 'https://keqingmains.com/q/skirk-quickguide/' if candidate.key=='Skirk' else 'https://keqingmains.com/q/nefer-quickguide/'})
    return {'priority':max((f['priority'] for f in findings),default=0),
            'status':'reaction conflict' if any(f['priority']==2 for f in findings) else 'tradeoff' if findings else 'no identified composition conflict',
            'findings':findings,'version':DOCUMENT['version'],
            'note':'Composition screening is not a validated rotation or aura simulation. No arbitrary numeric damage penalty is applied.'}
