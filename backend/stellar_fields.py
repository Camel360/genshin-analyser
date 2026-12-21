"""Isolated KQM field states driven by confirmed events, never inferred hit counts."""
from itertools import groupby
from pydantic import BaseModel, ConfigDict, Field, model_validator
from .special_reactions import SPEC, polestar_buffs


class ConfirmedApplication(BaseModel):
    model_config = ConfigDict(extra='forbid')
    attack_id: str = Field(min_length=1, max_length=128)
    time: float = Field(ge=0, le=3600, allow_inf_nan=False)


class PolestarRequest(BaseModel):
    model_config = ConfigDict(extra='forbid')
    created_at: float = Field(ge=0, le=3600, allow_inf_nan=False)
    creation_attack_id: str = Field(min_length=1, max_length=128)
    observed_at: float = Field(ge=0, le=3600, allow_inf_nan=False)
    applications: list[ConfirmedApplication] = Field(max_length=1024)

    @model_validator(mode='after')
    def chronological(self):
        if self.observed_at < self.created_at:
            raise ValueError('Observation must follow field creation.')
        if any(a.time < self.created_at or a.time > self.observed_at for a in self.applications):
            raise ValueError('Applications must fall between field creation and observation.')
        times = {}
        for a in self.applications:
            if a.attack_id in times and times[a.attack_id] != a.time:
                raise ValueError('Repeated target applications from one attack must share its time.')
            times[a.attack_id] = a.time
        return self


def polestar_state(body: PolestarRequest | dict) -> dict:
    body = PolestarRequest.model_validate(body) if isinstance(body, dict) else body
    result = {'source': SPEC['sources']['stellar'], 'buffs': None, 'missing': [],
              'scope': 'One confirmed, continuously present Polestar Field. Cryo/Electro ICD-filtered applications only.',
              'notes': ['The creation attack is excluded, including its multiple targets.',
                        'Each later attack contributes at most once across targets.',
                        'Buffs come from the last completed 4-second recording window, not the accumulating current window.']}
    elapsed = body.observed_at - body.created_at
    completed = int(elapsed // 4)
    applications = {a.attack_id: a.time - body.created_at for a in body.applications
                    if a.attack_id != body.creation_attack_id}
    current_start = 4 * completed
    result['current_window_start'] = body.created_at + current_start
    result['current_window_applications'] = sum(t >= current_start for t in applications.values())
    if completed == 0:
        result['missing'].append('The guide does not establish the initial buff before the first 4-second update.')
        return result
    start, end = 4 * (completed - 1), 4 * completed
    # KQM establishes durations, but not ordering of an application and reset in the same frame.
    if any(t > 0 and t % 4 == 0 and start <= t <= end for t in applications.values()):
        result['missing'].append('Application coincides with a field reset; same-frame ordering needs verified engine evidence.')
        return result
    count = sum(start <= t < end for t in applications.values())
    result['completed_window'] = {'start': body.created_at + start, 'end': body.created_at + end,
                                  'applications': count}
    result['buffs'] = polestar_buffs(min(12, count))
    result['buffs']['valid_from'] = body.created_at + end
    result['buffs']['valid_until'] = body.created_at + end + 4
    return result


class ConfirmedSwirl(ConfirmedApplication):
    event_id: str = Field(min_length=1, max_length=128)


class VortexRequest(BaseModel):
    model_config = ConfigDict(extra='forbid')
    observed_at: float = Field(ge=0, le=3600, allow_inf_nan=False)
    triggers: list[ConfirmedSwirl] = Field(max_length=1024)

    @model_validator(mode='after')
    def confirmed_events(self):
        if len({t.event_id for t in self.triggers}) != len(self.triggers):
            raise ValueError('Each confirmed reaction must have a distinct event identity.')
        if any(t.time > self.observed_at for t in self.triggers):
            raise ValueError('Reaction events must precede the observation.')
        times = {}
        for t in self.triggers:
            if t.attack_id in times and times[t.attack_id] != t.time:
                raise ValueError('Multiple target reactions from one attack must share its time.')
            times[t.attack_id] = t.time
        return self


def vortex_state(body: VortexRequest | dict) -> dict:
    body = VortexRequest.model_validate(body) if isinstance(body, dict) else body
    result = {'source': SPEC['sources']['stellar'], 'active': None, 'explosions': [], 'missing': [],
              'scope': 'One local area, initially no Vortex. Supplied events are confirmed Stellar Swirl reactions.',
              'notes': ['Initial Anemo damage does not apply an element; each Vortex explosion applies 1U Cryo.',
                        'A multi-target creation attack starts one level-1 Vortex. Later individual target reactions count separately.',
                        'Vortex growth changes explosion damage; premature detonation further increases area, not damage.',
                        'Contributor stats, reaction eligibility, application ownership and high-jump consumption are not inferred.']}
    active = None

    def explode(time: float, premature: bool):
        nonlocal active
        result['explosions'].append({'time': time, 'vortex_level': active['level'],
            'reaction_multiplier': 2 if active['level'] == 1 else 3,
            'premature': premature, 'cryo_gauge': 1,
            'high_jump_opportunity_until': time + 5})
        active = None

    for time, batch_iter in groupby(sorted(body.triggers, key=lambda t: t.time), key=lambda t: t.time):
        batch = list(batch_iter)
        if active and time == active['scheduled_explosion']:
            result['missing'].append('A trigger coincides with the timed explosion; same-frame ordering is unverified.')
            return result
        if active and time > active['scheduled_explosion']:
            explode(active['scheduled_explosion'], False)
        if active is None:
            if len({t.attack_id for t in batch}) > 1:
                result['missing'].append('Distinct attacks create/grow a Vortex at the same time; their order is required.')
                return result
            active = {'created_at': time, 'scheduled_explosion': time + 3, 'additional_triggers': 0, 'level': 1}
        else:
            count = active['additional_triggers'] + len(batch)
            if count > 5:
                result['missing'].append('A simultaneous batch crosses premature detonation and possible new creation; event order is required.')
                return result
            active['additional_triggers'] = count
            active['level'] = 2 if count >= 2 else 1
            if count == 5:
                explode(time, True)
    if active and body.observed_at >= active['scheduled_explosion']:
        explode(active['scheduled_explosion'], False)
    result['active'] = active
    return result
