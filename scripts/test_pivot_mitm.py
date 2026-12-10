#!/usr/bin/env python3
"""Exhaustive small-graph and seeded random correctness tests."""
import argparse
import itertools
from pathlib import Path
import random
import re
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
SOLVER = ROOT / "build" / "pivot_mitm"

def expected(n, edges):
    adj = [0]*n
    for u,v in edges:
        adj[u] |= 1<<v
        adj[v] |= 1<<u
    good = bytearray(1<<n)
    good[0] = 1
    counts = [0]*(n+1)
    counts[0] = 1
    for mask in range(1,1<<n):
        b = mask & -mask
        rest = mask ^ b
        if good[rest] and rest & adj[b.bit_length()-1] == rest:
            good[mask] = 1
            counts[mask.bit_count()] += 1
    return counts

def check(path, n, edges, cases):
    path.write_text(f"{n} {len(edges)}\n"+"".join(f"{u} {v}\n" for u,v in edges))
    want = expected(n,edges)
    for mode,k,order in cases:
        out = subprocess.check_output([str(SOLVER),str(path),"--mode",mode,"--budget",str(k),
                                      "--order",order,"--seconds","10"],text=True,timeout=12)
        assert "status=COMPLETE" in out, out
        got=list(map(int,re.search(r"counts=([0-9,]+)",out)[1].split(",")))
        assert want==got, (n,edges,mode,k,order,want,got)
    return len(cases)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--full",action="store_true",help="also exhaust all 5-vertex simple graphs")
    args=parser.parse_args()
    rng=random.Random(841771)
    checks=graphs=0
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)/"g.edges"
        for n in range(0,6 if args.full else 5):
            pairs=list(itertools.combinations(range(n),2))
            for mask in range(1<<len(pairs)):
                edges=[e for i,e in enumerate(pairs) if mask>>i&1]
                cases=[(mode,max(1,n//2),"clique3") for mode in ("direct","transform","adaptive","pure","pure-root")]
                checks+=check(path,n,edges,cases)
                graphs+=1
        for n in range(1,17):
            for p in (0,0.15,0.5,0.8,0.95,1):
                edges=[e for e in itertools.combinations(range(n),2) if rng.random()<p]
                cases=[(mode,k,order) for mode in ("direct","transform","adaptive")
                       for k,order in [(1,"high"),(max(1,n//2),"clique3"),(min(n,7),"peel"),(n,"low")]]
                cases += [("pure",1,"high"),("pure-root",1,"high")]
                checks+=check(path,n,edges,cases)
                graphs+=1
    print(f"PASS: {checks} coefficient-for-coefficient checks across {graphs} graphs (seed=841771)")
if __name__=="__main__":
    main()
