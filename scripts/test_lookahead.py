#!/usr/bin/env python3
from pathlib import Path
from test_pivot_mitm import expected
import itertools,random,re,subprocess,tempfile
ROOT=Path(__file__).resolve().parents[1]
rng=random.Random(938467)
checks=0
with tempfile.TemporaryDirectory() as d:
    p=Path(d)/'graph.edges'
    for n in [12,16,18]:
        for prob in [.25,.5,.75,.9]:
            e=[x for x in itertools.combinations(range(n),2) if rng.random()<prob]
            p.write_text(f'{n} {len(e)}\n'+''.join(f'{u} {v}\n' for u,v in e))
            want=expected(n,e)
            for name in ['pivot_mitm_ordering_lookahead','pivot_mitm_ordering_lookahead_wide']:
                for order,layout in itertools.product(['clique3','coloring'],['input','coloring']):
                    out=subprocess.check_output([str(ROOT/'build'/name),str(p),'--mode','adaptive','--budget',str(n//3),'--order',order,'--pivot','filtered-lookahead','--layout',layout,'--seconds','0'],text=True,timeout=60)
                    assert want==list(map(int,re.search(r'counts=([0-9,]+)',out)[1].split(','))),(n,prob,name,order,layout)
                    checks+=1
print(f'PASS {checks} exact filtered-lookahead histogram checks across 12 seeded graphs.')
