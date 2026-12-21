from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware

from .account import account_view, build_characters
from .catalog import GAME_DATA, MANIFEST, ROOT, load_characters
from .good import MAX_BYTES, ImportErrorDetail, location_for, parse_good
from .models import PreviewRequest, CompareRequest, SimulationDraftRequest, ExplanationRequest, FormulaBuildRequest
from .formula_library import build_inputs as formula_build_inputs, coverage as formula_coverage, MANIFEST as FORMULA_MANIFEST
from .special_reactions import SpecialReactionRequest, calculate as special_calculation, SPEC as SPECIAL_SPEC
from .stellar_fields import PolestarRequest, VortexRequest, polestar_state, vortex_state
from .aura_timeline import TimelineRequest,analyze_timeline
from .energy_timeline import EnergyRequest,analyze_energy,members_from_characters
from .kit_coverage import roster_coverage
from .xiangling_timeline import XianglingPlan,run_xiangling
from .party_timeline import PartyPlan,PartyTimeline,catalog as timeline_catalog
from .explanations import provider_status, evidence_for, deterministic_reply, model_reply, ProviderUnavailable
from .comparison import compare_rows
from .simulation_export import draft_config
from .simulation_results import inspect_result
from .capabilities import character_capabilities, coverage
from .recommendations import recommend
from .mechanics import PROFILES, VERSION, get_profile
from .storage import AccountStore
from .runtime_cache import active_characters, cached_recommendation, clear_caches

app = FastAPI(title='Genshin Team Lab', version='0.12.0', docs_url=None, redoc_url=None)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=['127.0.0.1', 'localhost', 'testserver'])
store = AccountStore()


@app.middleware('http')
async def local_headers(request, call_next):
    if request.method not in ('GET', 'HEAD', 'OPTIONS'):
        origin = request.headers.get('origin')
        if origin and origin not in ('http://127.0.0.1:8000', 'http://localhost:8000'):
            return JSONResponse({'detail': 'Account changes must originate from the local app.'}, status_code=403)
        if request.headers.get('sec-fetch-site') == 'cross-site':
            return JSONResponse({'detail': 'Cross-site account changes are blocked.'}, status_code=403)
    response = await call_next(request)
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['Referrer-Policy'] = 'no-referrer'
    response.headers['Content-Security-Policy'] = "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'self'; form-action 'self'"
    return response


@app.get('/api/health')
def health():
    return {'status': 'ok', 'application': 'Genshin Team Lab', 'version': '0.12.0'}


@app.get('/api/account')
def current_account():
    account,chars=active_characters(store)
    return account_view(account,chars)


@app.get('/api/data')
def data_coverage():
    profile_keys = set(PROFILES)
    from .mechanics import DOCUMENT
    return MANIFEST | {'mechanics_version':VERSION,'profile_count':len(PROFILES),'formula_library':formula_coverage(),'mechanic_discrepancies':DOCUMENT.get('discrepancies',[]),'characters': [{'key': key, 'name': value['name'], 'element': value['elementText'],
                'rarity': value['rarity'], 'weapon_type': value['weaponText'],
                'metadata_status': value['metadata_status'], 'release_version': value['release_version'],
                'advanced_mechanics': 'conditional formula sheet + limited reference action profile' if key in profile_keys else 'conditional formula sheet; reference action timeline unavailable' if key in FORMULA_MANIFEST['characters'] else 'combat formulas unavailable'}
                for key, value in GAME_DATA['characters'].items()]}


@app.get('/api/data/characters/{key}')
def character_description(key: str):
    if key not in GAME_DATA['characters']:
        raise HTTPException(404, 'Character metadata not found.')
    profile=get_profile(key)
    return {'metadata': GAME_DATA['characters'][key], 'profile':profile.model_dump() if profile else None,'structured_capabilities':character_capabilities(key),
            'mechanics_status': 'Limited researched reference action profile. Conditional per-hit formulas are separate.' if profile else 'Executable conditional formula sheet available; no researched 20-second action profile.' if key in FORMULA_MANIFEST['characters'] else 'No combat formula sheet for this identity.',
            'source': MANIFEST['sources']['genshin_db']}


@app.get('/api/data/coverage')
def all_coverage():
    return coverage() | {'formula_library':formula_coverage(),'full_kit_coverage':roster_coverage()}


@app.post('/api/formulas/builds')
def formula_builds(body: FormulaBuildRequest):
    _, characters = active_characters(store)
    by_key = {c.key:c for c in characters}
    if len({location_for(key) for key in body.team}) != len(body.team):
        raise HTTPException(422, 'Choose distinct character personas.')
    if any(key not in by_key for key in body.team):
        raise HTTPException(422, 'All selected characters must belong to the active account.')
    return {'builds':[formula_build_inputs(by_key[key]) for key in body.team],
            'coverage':formula_coverage(), 'note':'Read-only owned-build input. Calculations stay in the local browser; account and rankings are unchanged.'}


@app.get('/api/formulas/special/spec')
def special_spec():
    return SPECIAL_SPEC


@app.post('/api/formulas/special')
def special_reference(body: SpecialReactionRequest):
    return special_calculation(body)


@app.post('/api/formulas/special/polestar')
def polestar_reference(body: PolestarRequest):
    return polestar_state(body)


@app.post('/api/formulas/special/vortex')
def vortex_reference(body: VortexRequest):
    return vortex_state(body)


@app.post('/api/rotations/gauge')
def gauge_reference(body:TimelineRequest):
    return analyze_timeline(body)


@app.post('/api/rotations/energy')
def energy_reference(body:EnergyRequest):
    _,characters=active_characters(store)
    by_key={c.key:c for c in characters}
    if len({location_for(key) for key in body.team})!=len(body.team) or any(key not in by_key for key in body.team):
        raise HTTPException(422,'Choose distinct owned character personas.')
    try:
        return analyze_energy(body,members_from_characters([by_key[key] for key in body.team]))
    except ValueError as error:
        raise HTTPException(422,str(error)) from None


@app.post('/api/rotations/xiangling')
def xiangling_rotation(body:XianglingPlan):
    from dataclasses import replace
    from .effects import collect_effects
    from .equipment import contextual_stats
    if body.synthetic_reference:
        import copy
        characters=copy.deepcopy(load_characters())
        for character in characters:character.talents=[9,9,9]
    else:
        _,characters=active_characters(store)
    by_key={c.key:c for c in characters}
    if any(key not in by_key for key in body.team) or len({location_for(key) for key in body.team})!=len(body.team):
        raise HTTPException(422,'Choose distinct owned character personas.')
    party=[by_key[key] for key in body.team];conditions=body.conditions.model_dump()
    stats=contextual_stats(party,{c.key:c.stats for c in party},conditions)
    available=[e for e in collect_effects(party,stats,'Xiangling',None,conditions) if not e.id.startswith('xiangling_')]
    effects=list(available) if body.support_buffs_precast else []
    for window in body.support_windows:
        matches=[e for e in available if e.caster==window.caster and e.id==window.effect_id]
        if not matches:raise HTTPException(422,'Support effect is unavailable under the selected build/conditions.')
        effects += [replace(e,activation_time=window.start_frame/60,duration=(window.end_frame-window.start_frame)/60) for e in matches]
    try:
        result=run_xiangling(by_key['Xiangling'],stats,effects,body,conditions)
        result['build_source']='Synthetic reference; no account changes' if body.synthetic_reference else 'Actual owned builds'
        result['available_effects']=[{'caster':e.caster,'id':e.id,'name':e.name,'magnitude':e.magnitude,'snapshot':e.snapshot_capture} for e in available]
        return result
    except ValueError as error:raise HTTPException(422,str(error)) from None


@app.get('/api/rotations/party/catalog')
def party_timeline_catalog():
    return timeline_catalog()


@app.post('/api/rotations/party')
def party_rotation(body:PartyPlan):
    if body.synthetic_reference:
        from .synthetic import reference_party
        party=reference_party(body.team)
    else:
        _,characters=active_characters(store);by_key={c.key:c for c in characters}
        if any(key not in by_key for key in body.team):raise HTTPException(422,'Choose owned characters.')
        party=[by_key[key] for key in body.team]
    try:
        result=PartyTimeline(party,body).run()
        result['build_source']='Synthetic reference; no account changes' if body.synthetic_reference else 'Actual owned builds'
        return result
    except ValueError as error:raise HTTPException(422,str(error)) from None


@app.post('/api/import')
async def import_account(request: Request):
    length = request.headers.get('content-length')
    if length:
        try:
            if int(length) > MAX_BYTES:
                raise HTTPException(413, 'File exceeds the 10 MiB import limit.')
        except ValueError:
            raise HTTPException(400, 'Invalid content length.') from None
    payload = bytearray()
    async for chunk in request.stream():
        if len(payload) + len(chunk) > MAX_BYTES:
            raise HTTPException(413, 'File exceeds the 10 MiB import limit.')
        payload.extend(chunk)
    try:
        account = parse_good(bytes(payload))
    except ImportErrorDetail as error:
        raise HTTPException(422, str(error)) from None
    store.save(account)
    clear_caches()
    return account_view(account)


@app.post('/api/account/demo')
def use_demo():
    store.use_demo()
    clear_caches()
    return account_view(None)


@app.post('/api/preview')
@app.post('/api/recommendations')
def preview(body: PreviewRequest):
    if len({location_for(key) for key in body.team}) != 3:
        raise HTTPException(422, 'Choose three distinct characters.')
    account,characters = active_characters(store)
    catalog = {c.key: c for c in characters}
    if any(key not in catalog for key in body.team):
        raise HTTPException(422, 'Choose owned characters from the active account.')
    if body.driver is not None and body.driver not in body.team:
        raise HTTPException(422,'The chosen on-field character must be one of the selected three; Auto can select an on-field fourth candidate.')
    if len(set(body.conditions.skirk_crossing_sources))!=len(body.conditions.skirk_crossing_sources) or any(
        key not in body.team or key=='Skirk' or catalog[key].element not in ('Hydro','Cryo') for key in body.conditions.skirk_crossing_sources):
        raise HTTPException(422,'Confirmed Skirk sources must be distinct Hydro/Cryo core teammates other than Skirk. Use the separate fourth-member assumption for a candidate.')
    return cached_recommendation(store,body,characters)


@app.post('/api/compare')
def compare(body: CompareRequest):
    response=preview(body)
    available={r['character']['key'] for r in response['results']}
    if len(set(body.candidates))!=len(body.candidates) or any(key not in available for key in body.candidates):
        raise HTTPException(422,'Choose two or three distinct owned fourth-slot candidates outside the core.')
    return compare_rows(response,body.candidates)


@app.post('/api/simulation/draft')
def simulation_draft(body: SimulationDraftRequest):
    response=preview(body)
    row=next((r for r in response['results'] if r['character']['key']==body.candidate),None)
    if row is None: raise HTTPException(422,'Choose an owned fourth-slot candidate outside the core.')
    account,characters=active_characters(store)
    by_key={c.key:c for c in characters}
    return draft_config([by_key[key] for key in body.team]+[by_key[body.candidate]],row['context']['driver'],body.conditions.model_dump())


@app.post('/api/simulation/build')
def simulation_build(body: SimulationDraftRequest):
    response=preview(body)
    row=next((r for r in response['results'] if r['character']['key']==body.candidate),None)
    if row is None:raise HTTPException(422,'Choose an owned fourth-slot candidate outside the core.')
    _,characters=active_characters(store);by_key={c.key:c for c in characters}
    return draft_config([by_key[key] for key in body.team]+[by_key[body.candidate]],row['context']['driver'],body.conditions.model_dump(),build_only=True)


@app.get('/api/explanations/providers')
def explanation_providers():
    return provider_status()


@app.post('/api/simulation/results/inspect')
async def simulation_result(request: Request):
    raw=bytearray()
    async for chunk in request.stream():
        if len(raw)+len(chunk)>MAX_BYTES: raise HTTPException(413,'Simulation result exceeds 10 MiB.')
        raw.extend(chunk)
    try: return inspect_result(bytes(raw))
    except ValueError as error: raise HTTPException(422,str(error)) from None


def explanation_context(body):
    response=preview(body)
    available={r['character']['key'] for r in response['results']}
    if body.candidate not in available or body.other_candidate is not None and (body.other_candidate not in available or body.other_candidate==body.candidate):
        raise HTTPException(422,'Choose distinct owned fourth-slot candidates outside the core.')
    return evidence_for(response,body.candidate,body.other_candidate)


@app.post('/api/explanations/context')
def explanation_preview(body: ExplanationRequest):
    return explanation_context(body)


@app.post('/api/explanations')
def explain(body: ExplanationRequest):
    if not body.question.strip(): raise HTTPException(422,'Enter a follow-up question.')
    if body.provider=='openai' and not body.cloud_consent:
        raise HTTPException(403,'Choose to send the displayed result summary and question to OpenAI for this reply.')
    evidence=explanation_context(body)
    text=deterministic_reply(evidence,body.question); used='deterministic'; notice=None
    if body.provider!='deterministic':
        try: text=model_reply(evidence,body.question,body.provider,body.cloud_consent); used=body.provider
        except ProviderUnavailable as error: notice=str(error)+' Using the deterministic explanation.'
    return dict(text=text,provider=used,notice=notice,evidence=evidence,
        label='Grounded deterministic explanation' if used=='deterministic' else 'AI-selected explanation · server-verified statements only',
        sources=[dict(name='Profile research',url=get_profile(body.candidate).source.url)] if get_profile(body.candidate) else [],
        ranking_changed=False)


@app.get('/')
def index():
    return FileResponse(ROOT / 'frontend' / 'index.html')


app.mount('/static', StaticFiles(directory=ROOT / 'frontend'), name='static')
