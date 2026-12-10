#!/usr/bin/env python3
"""A labeled synthetic stress test: two cliques with imperfect cross edges.
Degree separation makes --order low select the 12-vertex support exactly."""
from pathlib import Path
import random,itertools,math,json

ROOT=Path(__file__).resolve().parents[1]
k,u=12,48
n=k+u
rng=random.Random(920281)
edges=[]
common=[0]*k
d=[0]*n
for a,b in itertools.combinations(range(n),2):
    if (a<k)==(b<k) or rng.random()<.65:
        edges.append((a,b));d[a]+=1;d[b]+=1
        if a<k<=b: common[a]|=1<<(b-k)
assert max(d[:k])<min(d[k:]), (d[:k],d[k:])
p=ROOT/'data/graphs/optional_stress_60.edges'
p.write_text(f'{n} {len(edges)}\n'+''.join(f'{a} {b}\n' for a,b in edges))
# Independent reference: explicitly enumerate subsets of the 12-clique;
# the compatible exterior is a clique, so its counts are binomial.
counts=[0]*(n+1)
counts[:u+1]=[math.comb(u,i) for i in range(u+1)]
for subset in range(1,1<<k):
    e=(1<<u)-1
    for i in range(k):
        if subset>>i&1:e&=common[i]
    c=e.bit_count()
    for j in range(c+1):counts[subset.bit_count()+j]+=math.comb(c,j)
print(n,len(edges),max(d[:k]),min(d[k:]),sum(counts),max(counts))
p.with_name('optional_stress_60_expected.json').write_text(json.dumps(counts)+'\n')
