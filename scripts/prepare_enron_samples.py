#!/usr/bin/env python3
"""Deterministic induced subgraphs of SNAP's Enron network bundled with the reference implementation."""
from pathlib import Path
import hashlib,json,sys
ROOT=Path(__file__).resolve().parents[1]
src=Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'data'/'benchmark_original'/'email-Enron.edges'
with src.open() as f:
 n,m=map(int,f.readline().split()); adj=[set() for _ in range(n)]
 for line in f:
  u,v=map(int,line.split()); assert u!=v;adj[u].add(v);adj[v].add(u)
assert (n,m)==(36692,183831)
assert sum(map(len,adj))==2*m
ranked=sorted(range(n),key=lambda v:(-len(adj[v]),v))
hub=ranked[0];ego=adj[hub]
ego_ranked=sorted(ego,key=lambda v:(-len(adj[v]&ego),v))
cases=[('enron_top_degree_120',ranked[:120]),('enron_top_degree_256',ranked[:256]),('enron_hub_ego_200',[hub]+ego_ranked[:199])]
provenance=[]
for name,vs in cases:
 vs=sorted(vs);loc={v:i for i,v in enumerate(vs)}
 e=sorted((loc[u],loc[v]) for u in vs for v in adj[u] if v in loc and u<v)
 p=ROOT/'data/graphs'/(name+'.edges')
 p.write_text(f'{len(vs)} {len(e)}\n'+''.join(f'{u} {v}\n' for u,v in e))
 provenance.append(dict(graph=p.name,n=len(vs),m=len(e),sha256=hashlib.sha256(p.read_bytes()).hexdigest(),
                       source="https://snap.stanford.edu/data/email-Enron.html",source_sha256=hashlib.sha256(src.read_bytes()).hexdigest(),
                       original_vertices=vs,hub=hub if 'ego' in name else None,
                       rule="highest global degree then vertex id" if 'top_degree' in name else "maximum degree hub; 199 neighbors with highest degree inside hub neighborhood, ties by id"))
 print(name,len(vs),len(e))
(ROOT/'data/enron_provenance.json').write_text(json.dumps(provenance,indent=2)+'\n')
