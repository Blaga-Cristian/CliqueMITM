#!/usr/bin/env python3
"""Read the DIMACS challenge binary clique format, preserve originals and verify header counts."""
import re, json, hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
ORIGINAL=ROOT/'data'/'dimacs_original'; GRAPHS=ROOT/'data'/'graphs'
BASE='https://archive.dimacs.rutgers.edu/pub/challenge/graph/benchmarks/clique/'
rows=[]
for p in sorted(ORIGINAL.glob('*.clq.b')):
    data=p.read_bytes()
    ll,rest=data.split(b'\n',1); l=int(ll); header=rest[:l].decode('ascii','replace'); payload=rest[l:]
    match=re.search(r'^p\s+\S+\s+(\d+)\s+(\d+)',header,re.M)
    assert match,(p,header)
    n,m=map(int,match.groups())
    assert len(payload)==sum(i//8+1 for i in range(n)),(p,len(payload),n)
    e=[]; offset=0
    for i in range(n):
        row=payload[offset:offset+i//8+1]; offset+=len(row)
        assert not row[i//8] & (0x80>>(i%8)),(p,i)
        for j in range(i):
            if row[j//8] & (0x80>>(j%8)):e.append((j,i))
    assert len(e)==m,(p,len(e),m)
    dest=GRAPHS/('dimacs_'+p.name.removesuffix('.clq.b')+'.edges')
    dest.write_text(f'{n} {m}\n'+''.join(f'{u} {v}\n' for u,v in sorted(e)))
    rows.append(dict(graph=dest.name,n=n,m=m,source=BASE+p.name,original_sha256=hashlib.sha256(data).hexdigest(),
                     converted_sha256=hashlib.sha256(dest.read_bytes()).hexdigest(),original_header=header))
    print(dest.name,n,m)
(ROOT/'data'/'dimacs_provenance.json').write_text(json.dumps(rows,indent=2)+'\n')
