#!/usr/bin/env python3
"""Check exact benchmark provenance and independently reconstruct all converted edges."""
from pathlib import Path
import csv, json, hashlib, re
ROOT=Path(__file__).resolve().parents[1]
D=ROOT/'data'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def edge_file(p):
    with p.open() as f:
        n,m=map(int,f.readline().split())
        e=[tuple(map(int,l.split())) for l in f if l.strip()]
    assert len(e)==m and len(set(e))==m
    assert all(0<=a<b<n for a,b in e)
    return n,m,set(e)
for row in json.loads((D/'dimacs_provenance.json').read_text()):
    src=D/'dimacs_original'/row['source'].rsplit('/',1)[1]
    converted=D/'graphs'/row['graph']
    assert sha(src)==row['original_sha256'] and sha(converted)==row['converted_sha256']
    n,m,e=edge_file(converted)
    assert (n,m)==(row['n'],row['m'])
    header_length,rest=src.read_bytes().split(b'\n',1)
    h=int(header_length);payload=rest[h:]
    assert re.search(fr'^p\s+\S+\s+{n}\s+{m}\s*$',rest[:h].decode('ascii','replace'),re.M)
    # Row i begins after floor(i/8)+1 bytes for each earlier row.
    expected={(j,i) for i in range(n) for j in range(i)
              if payload[sum(1+t//8 for t in range(i))+j//8] & (128>>(j%8))}
    assert e==expected
r=json.loads((D/'benchmark_provenance.json').read_text())
src=D/'benchmark_original'/'C125.9.clq';p=D/'graphs'/r['graph']
assert sha(src)==r['original_sha256'] and sha(p)==r['converted_sha256']
n,m,e=edge_file(p)
assert (n,m)==(r['n'],r['m'])
expected={tuple(sorted(int(x)-1 for x in l.split()[1:])) for l in src.read_text().splitlines() if l.startswith('e ')}
assert e==expected
src=D/'benchmark_original'/'email-Enron.edges'
with src.open() as f:
    n,m=map(int,f.readline().split()); original={tuple(sorted(map(int,l.split()))) for l in f if l.strip()}
assert len(original)==m and (n,m)==(36692,183831)
for r in json.loads((D/'enron_provenance.json').read_text()):
    p=D/'graphs'/r['graph']
    assert sha(src)==r['source_sha256'] and sha(p)==r['sha256']
    n,m,e=edge_file(p);assert (n,m)==(r['n'],r['m'])
    loc={v:i for i,v in enumerate(r['original_vertices'])}
    assert e=={(loc[a],loc[b]) for a,b in original if a in loc and b in loc}
for f in (ROOT/'results'/'journal600').glob('*.csv'):
    for row in csv.DictReader(f.open()):
        assert sha(D/'graphs'/row['graph'])==row['sha256']
print('PASS: 15 DIMACS binary graphs, C125.9 ASCII, 3 Enron induced graphs and journal CSV input hashes verified.')
