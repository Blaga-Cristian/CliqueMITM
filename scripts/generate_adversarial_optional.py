#!/usr/bin/env python3
"""Complement stars across a planted support and a large exterior clique.

Vertices 0..b-1 are planted support; exterior b..b+br-1 is a clique.
Each support vertex i is nonadjacent to precisely the r vertices of its
own exterior group. Membership groups are contiguous in vertex order.
The low-degree selector picks the planted vertices first because r>=2.
"""
import json, math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'data'/'graphs'
def generate(b,r,support):
    p=b*r;n=b+p
    name=f'adv_optional_{support}_b{b}_r{r}'
    e=[(i,j) for i in range(n) for j in range(i+1,n)
       if ((i>=b) or (j<b and support=='clique') or (i<b<=j and (j-b)//r!=i))]
    (OUT/(name+'.edges')).write_text(f'{n} {len(e)}\n'+''.join(f'{u} {v}\n' for u,v in e))
    counts=[0]*(n+1)
    for t in (range(b+1) if support=='clique' else range(2)):
        ways=math.comb(b,t)
        for j in range(p-r*t+1):
            counts[t+j]+=ways*math.comb(p-r*t,j)
    assert counts[:3]==[1,n,len(e)]
    (OUT/(name+'_expected.json')).write_text(json.dumps(counts)+'\n')
    print(name,n,len(e),'max planted-path optional pivots',p)
def generate_distinct_pairs(b=20,r=4):
    # All cross masks are distinct: each exterior vertex misses a unique pair.
    missing=[{i,(i+d)%b} for d in range(1,r+1) for i in range(b)]
    assert len({tuple(sorted(x)) for x in missing})==b*r
    p=len(missing);n=b+p
    name=f'adv_optional_distinct_pairs_b{b}_r{r}'
    e=[(i,j) for i in range(n) for j in range(i+1,n)
       if i>=b or (i<b<=j and i not in missing[j-b])]
    (OUT/(name+'.edges')).write_text(f'{n} {len(e)}\n'+''.join(f'{u} {v}\n' for u,v in e))
    counts=[0]*(n+1)
    for j in range(p+1):
        counts[j]+=math.comb(p,j)
    for i in range(b):
        degree=sum(i not in mask for mask in missing)
        for j in range(degree+1):
            counts[j+1]+=math.comb(degree,j)
    assert counts[:3]==[1,n,len(e)]
    (OUT/(name+'_expected.json')).write_text(json.dumps(counts)+'\n')
    print(name,n,len(e),'max optional pivots',p,'distinct cross masks',len(missing))

if __name__=='__main__':
    generate(20,4,'independent')
    generate(20,3,'clique')
    generate_distinct_pairs()
