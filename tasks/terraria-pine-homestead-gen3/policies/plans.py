from env.parts import frame

def sequence(plan):
    if plan == 'nothing':
        return
    if plan not in ('reuse', 'extra_table', 'shortcut'):
        raise ValueError(f'Unknown plan: {plan!r}')
    if plan!='shortcut':
        for k in frame[:5]:yield 'transfer',k
        yield 'transfer','bench'
        yield ('push',)
        if plan=='extra_table':yield 'transfer','table'
        for k in (*[f'rear{i}' for i in range(4)],'chair','door','torch',*[side+str(i) for i in range(4) for side in ('left','right')],*frame[-3:]):
            yield 'transfer',k
            if k=='torch':yield ('ignite',)
    yield ('check',)

