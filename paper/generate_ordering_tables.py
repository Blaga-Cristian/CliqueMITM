#!/usr/bin/env python3
"""Regenerate ACM manuscript tables from exact recorded ordering-ablation data."""
from pathlib import Path
import csv, statistics as stats, collections, math
P=Path(__file__).resolve().parent
D=P.parent/'results'/'ordering600'
def read(name):return list(csv.DictReader((D/name).open()))
screen=read('screen.csv')
repeats=read('repeats.csv')
factorial=read('factorial.csv')
data={(r['graph'], r['order'],r['pivot'],r['layout']):r for r in screen}
graphs=[
('ER100_p88_s88100.edges','ER100 (.88)'),('rand_85_093_9301.edges','ER85 (.93)'),('ER120_p80_s80120.edges','ER120 (.80)'),
('moon_69_shuffle_11.edges','Moon--Moser 69'),('moon_81_shuffle_62026.edges','Moon--Moser 81'),
('dimacs_brock200_1.edges',r'brock200\_1'),('dimacs_brock200_3.edges',r'brock200\_3'),
('dimacs_brock200_4.edges',r'brock200\_4'),('dimacs_hamming8-4.edges','hamming8-4'),('dimacs_hamming6-2.edges','hamming6-2'),
('dimacs_johnson16-2-4.edges','johnson16-2-4'),('dimacs_keller4.edges','keller4'),('dimacs_MANN_a9.edges',r'MANN\_a9'),
('enron_top_degree_256.edges','Enron-256'),('adv_optional_independent_b20_r4.edges','Optional-chain 100')]
base=('clique3','degree','input')
def table(caption, label, header, rows, align, note=None):
    lines=[r'\begin{table}[t]',r'\caption{'+caption+'}',r'\label{'+label+'}',r'\centering\small',r'\begin{tabular}{'+align+'}',r'\toprule',' & '.join(header)+r'\\',r'\midrule']
    lines+=[' & '.join(str(s) for s in row)+r'\\' for row in rows]
    lines += [r'\bottomrule',r'\end{tabular}']
    if note:lines+=[r'\par\smallskip\footnotesize '+note]
    return '\n'.join(lines+[r'\end{table}',''])
def sec(r):return float(r['cpu_ms'])/1000
def entry(r,best):
    if not r:return r'\NA'
    if r['status']=='TIMEOUT':return r'\TO'
    assert r['status']=='COMPLETE',r
    v=sec(r)
    return r'\textbf{'+f'{v:.3f}'+'}' if v==best else f'{v:.3f}'
def screening(configs, labels, name, cap, desc):
    rows=[]
    for g,display in graphs:
        rs=[data.get((g,*c)) for c in configs]
        if all(r is None for r in rs[1:]):continue
        valid=[sec(r) for r in rs if r and r['status']=='COMPLETE']
        k=data[(g,*base)]['budget']
        rows.append([display,k]+[entry(r,min(valid)) for r in rs])
    return table(cap,'tab:ord-'+name,['Instance','$k$']+labels,rows,'lr'+'r'*len(configs),desc+r' Bold: lowest observed CPU time in the row; \TO: wall-clock timeout; \NA: not tested.')
output=''
output+=screening([(o,'degree','input') for o in ['clique3','high','low','peel','coloring']],['Clique3','High','Low','Peel','Color'],'support','Support-block selection ablation: CPU seconds, with a 600-s external wall limit.','Degree pivot and input layout.')
output+=screening([('clique3',p,'input') for p in ['degree','support-tie','optional-cost','hold-cost']],['Degree','Support-tie','Optional-cost','Hold-cost'],'pivot','Pivot-selection ablation: CPU seconds, with a 600-s external wall limit.','Clique3 support and input layout.')
output+=screening([('clique3','degree',l) for l in ['input','degeneracy','reverse-degeneracy','coloring']],['Input','Degeneracy','Reverse','Color'],'layout','Vertex-layout ablation: CPU seconds, with a 600-s external wall limit.','Identical support blocks (Clique3) and degree pivot.')
# Targeted repeats, as fresh medians not mixed with screening.
groups=collections.defaultdict(list)
for r in repeats:
    assert r['status']=='COMPLETE'
    groups[(r['graph'],r['order'],r['pivot'],r['layout'])].append(sec(r))
rows=[]
for g,display in graphs:
    if (g,*base) not in groups:continue
    b=groups[(g,*base)]
    for key,v in groups.items():
        if key[0]!=g or key[1:]==base:continue
        assert len(b)==len(v)
        o,p,l=key[1:]
        name= ('low' if o=='low' else 'peel' if o=='peel' else 'color' if o=='coloring' else '')+(' + ' if o!='clique3' and p!='degree' else '')+('optional-cost' if p=='optional-cost' else '')
        rows.append([display,name,len(v),f'{stats.median(b):.3f}',f'{stats.median(v):.3f}',f'{stats.median(b)/stats.median(v):.2f}'])
output+=table('Targeted repeats on the same assigned CPU, with baseline and variant measured in randomized order. Median CPU seconds and ratio of medians.','tab:ord-repeat',['Instance','Variant','$r$','Baseline','Variant (s)','Ratio'],rows,'llrrrr',r'Baseline: Clique3/degree/input. Independent graph lanes can overlap; these are not isolated trials.')
(P/'ordering_tables.tex').write_text(output)
# Full cross-product, sequential experimental phase.
fac=collections.defaultdict(list)
for r in factorial:
    assert r['status'] in ['COMPLETE','TIMEOUT'],r
    fac[(r['graph'],r['order'],r['pivot'],r['layout'])].append(r)
gs=['ER120_p80_s80120.edges','dimacs_brock200_3.edges','dimacs_johnson16-2-4.edges']
cs=[(o,p,l) for o in ['clique3','coloring'] for p in ['degree','optional-cost'] for l in ['input','degeneracy']]
if len(factorial)==56:
    assert all(len(fac[g,*c])==n for g,n in zip(gs,[2,2,3]) for c in cs)
    med={}
    for g in gs:
        for c in cs:
            rr=fac[g,*c]
            if any(r['status']=='TIMEOUT' for r in rr):med[g,*c]=None
            else:med[g,*c]=stats.median([sec(r) for r in rr])
    mins={g:min(v for c in cs if (v:=med[g,*c]) is not None) for g in gs}
    rows=[]
    for c in cs:
        times=[]
        for g in gs:
            v=med[g,*c]
            times.append(r'\TO' if v is None else (r'\textbf{'+f'{v:.3f}'+'}' if v==mins[g] else f'{v:.3f}'))
        rows.append(['Clique3' if c[0]=='clique3' else 'Color','Degree' if c[1]=='degree' else 'Opt.-cost','Input' if c[2]=='input' else 'Deg.',*times])
    (P/'ordering_factorial.tex').write_text(table(r'Sequential factorial study ($2\times2\times2$ configurations). Median CPU seconds at fixed budgets: ER120 $k=20$, Brock $k=16$, Johnson $k=12$.','tab:ord-factorial',['Support','Pivot','Layout','ER120',r'brock200\_3','johnson16-2-4'],rows,'lllrrr',r'Two repetitions per cell for ER120 and Brock, three for Johnson; no concurrent benchmark jobs. Bold: lowest observed median.'))
    for g in gs:
        b=med[g,*base]
        print(g, 'baseline',round(b,3), 'best', [(c,round(med[g,*c],3),round(b/med[g,*c],3)) for c in cs if med[g,*c]==mins[g]])
else:
    print('Factorial study pending:',len(factorial),'of 56 runs')
