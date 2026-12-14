#!/usr/bin/env python3
"""Exhaustive policy cross-product on seeded small graphs and multiword families."""
import itertools,math,random,re,subprocess,tempfile
from pathlib import Path
from test_pivot_mitm import expected
from benchmark_ordering import ORDERS,PIVOTS,LAYOUTS
ROOT=Path(__file__).resolve().parents[1]
rng=random.Random(568392)
checks=graphs=0
def invoke(exe,path,order,pivot,layout,k,mode='adaptive'):
    global checks
    o=subprocess.check_output([str(ROOT/'build'/exe),str(path),'--mode',mode,'--order',order,'--pivot',pivot,'--layout',layout,'--budget',str(k),'--seconds','0'],text=True,timeout=60)
    assert 'status=COMPLETE' in o,o
    h=list(map(int,re.search(r'counts=([0-9,]+)',o)[1].split(',')))
    signature=re.search(r'support_signature=(\d+)',o)[1]
    checks+=1
    return h,signature
def write_graph(path,n,edges):
    path.write_text(f'{n} {len(edges)}\n'+''.join(f'{u} {v}\n' for u,v in edges))
with tempfile.TemporaryDirectory() as d:
    p=Path(d)/'graph.edges'
    for n,prob in itertools.product([2,4,8,12,16],[0.12,0.5,0.88]):
        edges=[e for e in itertools.combinations(range(n),2) if rng.random()<prob]
        write_graph(p,n,edges);want=expected(n,edges);graphs+=1
        for exe in ['pivot_mitm_ordering','pivot_mitm_ordering_wide']:
            for order in ORDERS:
                sigs=set()
                for pivot,layout in itertools.product(PIVOTS,LAYOUTS):
                    got,sig=invoke(exe,p,order,pivot,layout,max(1,n//2))
                    assert got==want,(n,prob,exe,order,pivot,layout)
                    sigs.add(sig)
                assert len(sigs)==1,(n,prob,exe,order,sigs)
        if n==12:
            for mode,pivot,layout in itertools.product(['direct','transform'],PIVOTS,LAYOUTS):
                got,_=invoke('pivot_mitm_ordering',p,'coloring',pivot,layout,6,mode)
                assert got==want,(n,mode,pivot,layout)
    for n in [65,127,128,129,191,192,193,255,256]:
        edges=[(i,j) for i in range(n//2) for j in range(n//2,n)]
        write_graph(p,n,edges);graphs+=1;want=[1,n,len(edges)]+[0]*(n-2)
        for pivot,layout in itertools.product(PIVOTS,LAYOUTS):
            got,_=invoke('pivot_mitm_ordering_wide',p,'coloring',pivot,layout,8)
            assert got==want,(n,pivot,layout)
    # Large coefficient / bit-boundary validation independently of exhaustive clique listing.
    for n in [65,128,129,256]:
        sizes=[n//2,n-n//2] if n in [65,129] else [n]
        groups=[i for i,size in enumerate(sizes) for _ in range(size)]
        edges=[(i,j) for i,j in itertools.combinations(range(n),2) if groups[i]==groups[j]]
        write_graph(p,n,edges);graphs+=1
        want=[1]+[sum(math.comb(s,k) for s in sizes if k<=s) for k in range(1,n+1)]
        for order,pivot,layout in itertools.product(['coloring','peel'],PIVOTS,['input','coloring']):
            got,_=invoke('pivot_mitm_ordering_wide',p,order,pivot,layout,8)
            assert got==want,(n,order,pivot,layout)
print(f'PASS {checks} exact histogram checks across {graphs} graphs; all selector/pivot/layout combinations on seeded small graphs; multiword boundaries to n=256; support signatures invariant across layouts and pivots.')
