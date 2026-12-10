#!/usr/bin/env python3
"""Verify all completed benchmark histograms against independent formulas."""
import csv,json,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
count=0
for path in sorted((ROOT/'results/adversarial_optional').glob('*.csv')):
    with open(path) as f:
        rows=csv.DictReader(f)
        if 'status' not in (rows.fieldnames or []): continue
        for row in rows:
            if row['status']!='COMPLETE': continue
            graph=ROOT/'data/graphs'/row['graph']
            expected=json.loads(graph.with_name(graph.stem+'_expected.json').read_text())
            assert hashlib.sha256(graph.read_bytes()).hexdigest()==row['sha256']
            assert row['histogram']==';'.join(map(str,expected)),(path,row['solver'],row['budget'])
            assert hashlib.sha256(row['histogram'].encode()).hexdigest()==row['histogram_sha256']
            count+=1
print(f'{count} completed runs independently verified.')
