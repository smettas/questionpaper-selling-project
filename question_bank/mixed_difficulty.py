"""Strict difficulty quotas and bounded allocation using existing family matching."""
from collections import Counter, defaultdict, deque
from random import SystemRandom
from .diversity import match_slots, unique_candidates

DIFFICULTIES = ('easy', 'moderate', 'hard')
rng = SystemRandom()


def difficulty_counts(data, total):
    mode = data.get('difficulty', '')
    if mode not in ('', 'easy', 'moderate', 'hard', 'mixed'):
        raise ValueError('Invalid difficulty.')
    raw = data.get('difficulty_counts')
    if mode != 'mixed':
        if raw is not None:
            raise ValueError('Select Mixed (Custom) to enter difficulty counts.')
        return dict.fromkeys(DIFFICULTIES, 0) | {mode: total} if mode else None
    if not isinstance(raw, dict) or set(raw) != set(DIFFICULTIES):
        raise ValueError('Enter Easy, Moderate and Hard counts.')
    if any(type(n) is not int or not 0 <= n <= total for n in raw.values()) or sum(raw.values()) != total:
        raise ValueError(f'Difficulty counts must be nonnegative whole numbers adding up to {total}.')
    return {d: raw[d] for d in DIFFICULTIES}


def allocate_mixed(groups, quotas, candidates):
    """groups: ordered slot group labels; candidates[group]: balanced row/family pairs.
    Flow determines group/difficulty counts; existing matcher enforces distinct
    families. Retry alternate feasible flows on cross-group family conflicts.
    Never return an incorrect allocation; bounded search may report shortage.
    """
    required = Counter(groups)
    pools = {(g,d): list(unique_candidates((r,f) for r,f in candidates[g] if r[3] == d))
             for g in required for d in DIFFICULTIES if quotas[d]}
    for d,n in quotas.items():
        available = len({f for g in required for r,f in pools.get((g,d),())})
        if available < n:
            raise ValueError(f'{d.title()}: requested {n}, available {available} distinct question templates.')
    for attempt in range(24):
        edges = defaultdict(dict)
        def edge(a,b,n):
            edges[a][b] = n; edges[b][a] = 0
        source, sink = ('source',), ('sink',)
        order = list(required); rng.shuffle(order)
        for g in order:
            edge(source, ('group',g), required[g]); ds = list(DIFFICULTIES); rng.shuffle(ds)
            for d in ds:
                if quotas[d]: edge(('group',g), ('diff',d), min(required[g],len(pools[g,d])))
        for d,n in quotas.items():
            if n: edge(('diff',d), sink,n)
        flow = 0
        while True:
            parents = {source: None}; queue = deque([source])
            while queue and sink not in parents:
                a=queue.popleft()
                for b,n in edges[a].items():
                    if n>0 and b not in parents: parents[b]=a; queue.append(b)
            if sink not in parents: break
            b=sink; amount=len(groups)
            while parents[b] is not None:
                a=parents[b]; amount=min(amount,edges[a][b]); b=a
            b=sink
            while parents[b] is not None:
                a=parents[b]; edges[a][b]-=amount; edges[b][a]+=amount; b=a
            flow+=amount
        if flow != len(groups):
            raise ValueError('Not enough questions for the requested difficulty and section/type quotas. Adjust counts or widen the syllabus.')
        by_group={g:[d for d in DIFFICULTIES for _ in range(edges.get(('diff',d),{}).get(('group',g),0))] for g in required}
        for ds in by_group.values(): rng.shuffle(ds)
        jobs=[(g,by_group[g].pop()) for g in groups]
        # Limiting each pool to N distinct families is safe for N slots.
        assigned,_=match_slots(jobs,{k:v[:len(groups)] for k,v in pools.items()})
        if assigned is not None:
            return [assigned[i] for i in range(len(groups))]
    raise ValueError('Unable to allocate distinct templates across the requested difficulty and format quotas. Adjust counts or widen the syllabus.')
