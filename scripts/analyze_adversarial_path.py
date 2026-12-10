#!/usr/bin/env python3
"""Replay the solver's first support block and all-pivot SCT path."""
import argparse, csv
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def bits(x):
    while x:
        v=(x&-x).bit_length()-1
        yield v
        x&=x-1
def count_upto_three(adj, vertices):
    count=1
    for v in bits(vertices):
        vertices^=1<<v
        count+=1
        b=vertices&adj[v]
        for w in bits(b):
            b^=1<<w
            count+=1+(b&adj[w]).bit_count()
    return count
def analyze(path,k,order):
    with open(path) as f:
        n,m=map(int,f.readline().split()); adj=[0]*n
        for line in f:
            u,v=map(int,line.split()); adj[u]|=1<<v;adj[v]|=1<<u
    allv=(1<<n)-1
    if order=='low':
        support=sorted(range(n),key=lambda v:(adj[v].bit_count(),v))[:k]
        a=sum(1<<v for v in support)
    elif order=='clique3':
        left=0;pool=allv
        for _ in range(n-k):
            v=min(bits(pool),key=lambda v:(count_upto_three(adj,adj[v]&left),adj[v].bit_count(),v))
            left|=1<<v;pool^=1<<v
        a=pool
    else: raise ValueError(order)
    outside=allv^a
    any_mask=0;common_mask=outside
    for v in bits(a):
        any_mask|=adj[v];common_mask&=adj[v]
    candidates=outside&any_mask
    p=0
    while candidates:
        v=max(bits(candidates),key=lambda v:((candidates&adj[v]).bit_count(),-v))
        p|=1<<v;candidates&=adj[v]
    return dict(graph=path.name,budget=k,order=order,
                planted_support_selected=(a&((1<<20)-1)).bit_count(),
                first_path_optional=p.bit_count(),first_path_partial=(p&any_mask&~common_mask).bit_count(),
                first_path_universal=(p&common_mask).bit_count(),
                support_vertices=';'.join(map(str,bits(a))))
if __name__=='__main__':
    i=ROOT/'data/graphs/adv_optional_independent_b20_r4.edges'
    c=ROOT/'data/graphs/adv_optional_clique_b20_r3.edges'
    d=ROOT/'data/graphs/adv_optional_distinct_pairs_b20_r4.edges'
    cases=[(d,k,'low') for k in (8,12,20)]+[(i,k,'low') for k in (4,8,12,16,20,24)]+[(c,k,'low') for k in (4,8,12,16,20)]+[(i,20,'clique3')]
    rows=[analyze(*case) for case in cases]
    out=ROOT/'results/adversarial_optional/first_paths.csv'
    with out.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
    for row in rows: print(row)
