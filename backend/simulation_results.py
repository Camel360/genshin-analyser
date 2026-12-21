"""Bounded inspection of external gcsim JSON; no execution or account mutation."""
import math
import re
from .good import decode, ImportErrorDetail

def inspect_result(raw):
    try:
        data=decode(raw)
        if not isinstance(data,dict) or data.get('schema_version') != {'major':'4','minor':'2'}:
            raise ValueError('Only the validated gcsim result schema 4.2 is supported.')
        version=data.get('sim_version')
        if not isinstance(version,str) or not re.fullmatch('[a-f0-9]{40}',version):
            raise ValueError('Result must identify its gcsim engine commit.')
        stats=data['statistics']; chars=data['character_details']
        if not isinstance(chars,list) or not 1<=len(chars)<=4: raise ValueError('Expected one to four simulated characters.')
        def number(v):
            if type(v) not in (int,float) or not math.isfinite(v) or not 0<=v<=1e12:
                raise ValueError('Result quantities must be finite nonnegative numbers.')
            return v
        def metric(row): return dict(mean=number(row['mean']),sd=number(row.get('sd',0)))
        count=stats['iterations']
        if type(count) is not int or not 1<=count<=10000000: raise ValueError('Invalid simulation iteration count.')
        duration=metric(stats['duration'])
        if not 0<duration['mean']<=3600: raise ValueError('Invalid simulation duration.')
        contributions=stats['character_dps']
        if not isinstance(contributions,list) or len(contributions)!=len(chars): raise ValueError('Character contribution count mismatch.')
        rows=[]
        for c,dps in zip(chars,contributions):
            name=c['name']
            if not isinstance(name,str) or not re.fullmatch('[a-z0-9_]{1,80}',name): raise ValueError('Invalid simulator character name.')
            rows.append(dict(name=name,dps=metric(dps)))
        if len({r['name'] for r in rows})!=len(rows): raise ValueError('Duplicate simulated character.')
        config=data['config_file']
        if not isinstance(config,str) or len(config)>65536: raise ValueError('Simulation script exceeds the display limit.')
        failed=stats.get('failed_actions',[])
        if not isinstance(failed,list) or len(failed)>4: raise ValueError('Invalid failed-action statistics.')
        failures=[]
        for i,entry in enumerate(failed):
            if not isinstance(entry,dict) or len(entry)>20: raise ValueError('Invalid action statistics.')
            for reason,row in entry.items():
                if not isinstance(reason,str) or not re.fullmatch('[a-z_]{1,80}',reason): raise ValueError('Invalid action reason.')
                amount=metric(row)['mean']
                if amount: failures.append(dict(character=rows[i]['name'] if i<len(rows) else 'unknown',reason=reason,mean=amount))
        def sources(field,limit):
            entries=stats.get(field,[])
            if not isinstance(entries,list) or len(entries)>limit:raise ValueError('Invalid source statistic list.')
            result=[]
            for index,entry in enumerate(entries):
                values=entry.get('sources',{})
                if not isinstance(values,dict) or len(values)>100:raise ValueError('Invalid source statistics.')
                if any(not isinstance(name,str) or not re.fullmatch('[a-z0-9_-]{1,80}',name) for name in values):raise ValueError('Invalid source statistic key.')
                result.append(dict(index=index,values={name:metric(value) for name,value in values.items()}))
            return result
        reactions=sources('source_reactions',len(chars))
        energy=sources('total_source_energy',len(chars))
        aura=sources('target_aura_uptime',20)
        field_time=stats.get('field_time',[])
        if not isinstance(field_time,list) or len(field_time)>len(chars):raise ValueError('Invalid field-time statistics.')
        return dict(engine='gcsim',schema='4.2',engine_commit=version,iterations=count,duration=duration,
            dps=metric(stats['dps']),characters=rows,failed_actions=failures,config=config,
            reaction_ownership=reactions,energy_received=energy,aura_uptime=aura,field_time=[metric(value) for value in field_time],
            warning='Imported external simulation; file authenticity is not established. Review the script and builds. This result is separate from reference rankings.',
            engine_validated=version=='1f9c1f2e9698239a24b44e38a21358a00fd16bff',
            warnings_present=bool(stats.get('warnings')),ranking_changed=False)
    except (KeyError,TypeError,IndexError,ImportErrorDetail) as error:
        raise ValueError('Invalid or incomplete gcsim result JSON.') from None
