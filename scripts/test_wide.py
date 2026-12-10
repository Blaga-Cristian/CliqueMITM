#!/usr/bin/env python3
"""Check widened representation against brute force and closed-form multiword cases."""
import math,random,re,subprocess,tempfile,itertools
from pathlib import Path
import test_pivot_mitm as base
ROOT=Path(__file__).resolve().parents[1]
SOLVER=ROOT/'build/pivot_mitm_wide'
base.SOLVER=SOLVER
rng=random.Random(9212026)
checked=0
with tempfile.TemporaryDirectory() as d:
 p=Path(d)/'graph.edges'
 for n in range(1,17):
  for prob in (0.15,0.5,0.85):
   e=[(i,j) for i in range(n) for j in range(i+1,n) if rng.random()<prob]
   cases=[(mode,max(1,n//2),order) for mode in ('direct','transform','adaptive') for order in ('low','clique3')]+[('pure',1,'high'),('pure-root',1,'high')]
   checked+=base.check(p,n,e,cases)
 for n in [65,127,128,129,191,192,193,255,256]:
  sizes=[n] if n in [128,129,256] else [n//2,n-n//2]
  group=[g for g,q in enumerate(sizes) for i in range(q)]
  e=[(i,j) for i in range(n) for j in range(i+1,n) if group[i]==group[j]]
  expected=[1]+[sum(math.comb(q,k) for q in sizes if k<=q) for k in range(1,n+1)]
  p.write_text(f'{n} {len(e)}\n'+''.join(f'{u} {v}\n' for u,v in e))
  for mode in ('pure','pure-root','direct','transform','adaptive'):
   o=subprocess.check_output([str(SOLVER),str(p),'--mode',mode,'--budget','8','--order','low','--seconds','0'],text=True,timeout=60)
   got=list(map(int,re.search(r'counts=([0-9,]+)',o)[1].split(',')))
   assert got==expected,(n,mode)
   checked+=1
  # complete bipartite (nontrivial cross-word constraints) with known polynomial.
  e=[(i,j) for i in range(n//2) for j in range(n//2,n)]
  p.write_text(f'{n} {len(e)}\n'+''.join(f'{u} {v}\n' for u,v in e))
  expected=[1,n,len(e)]+[0]*(n-2)
  for mode in ('pure','direct','transform','adaptive'):
   o=subprocess.check_output([str(SOLVER),str(p),'--mode',mode,'--budget','8','--order','low','--seconds','0'],text=True,timeout=60)
   got=list(map(int,re.search(r'counts=([0-9,]+)',o)[1].split(',')))
   assert got==expected,(n,mode)
   checked+=1
print(f'PASS {checked} checks on 48 seeded small and 18 multiword closed-form graphs; n up to 256.')
