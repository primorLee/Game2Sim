from .match import play


def run(plan,seed,rules_off=()):
    if rules_off or plan not in ('combine','chase','nothing','solo'):
        raise ValueError((plan,rules_off))
    score,events,_=play((plan,'chase'),seed)
    diff=score[0]-score[1]
    events.append(dict(t=60,event='full_time',blue=score[0],red=score[1]))
    return dict(start=dict(seed=seed,kickoff=seed%2),completed=diff>0,timed_out=False,
                seconds=60,source_score=score[0],benchmark_score=diff,
                events=events,notes=f'Blue {score[0]} - {score[1]} Red')
