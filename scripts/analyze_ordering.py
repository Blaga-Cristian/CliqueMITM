#!/usr/bin/env python3
"""Audit the ordering ablation and regenerate paper-ready summaries/figures."""
import csv, collections, math, statistics, hashlib
from benchmark_ordering import ROOT, RESULTS, GRAPHS, BASE, ORDERS, PIVOTS, LAYOUTS, CORE, known_histograms
D=RESULTS/'ordering600'
def cfg(r):return (r['order'],r['pivot'],r['layout'])
def complete(r):return bool(r and r['status']=='COMPLETE')
def seconds(r,f='cpu_ms'):
    if not r:return '—'
    if r['status']=='TIMEOUT':return 'TO'
    if not complete(r):return r['status']
    return f"{float(r[f])/1000:.3f}"
def ratio(base,r,f='cpu_ms'):
    if complete(base) and complete(r):return float(base[f])/float(r[f])
    return None
def pretty(g):
    return {'rand_85_093_9301.edges':'ER85 (.93)','ER100_p88_s88100.edges':'ER100 (.88)','ER120_p80_s80120.edges':'ER120 (.80)','moon_69_shuffle_11.edges':'Moon–Moser 69','moon_81_shuffle_62026.edges':'Moon–Moser 81','enron_top_degree_256.edges':'Enron induced 256','adv_optional_independent_b20_r4.edges':'Optional-chain 100'}.get(g,g.removeprefix('dimacs_').removesuffix('.edges'))
def read(f):return list(csv.DictReader(f.open()))
def table(headers,rows):
    return '\n'.join(['| '+' | '.join(headers)+' |','| '+' | '.join(['---']*len(headers))+' |',*['| '+' | '.join(map(str,row))+' |' for row in rows]])
def run():
    scr=read(D/'screen.csv')
    rep=read(D/'repeats.csv') if (D/'repeats.csv').exists() else []
    allrows=scr+rep
    ref=known_histograms()
    assert all(r['status'] in ['COMPLETE','TIMEOUT'] for r in allrows),[(r['graph'],r['status'],r.get('diagnostic')) for r in allrows if r['status'] not in ['COMPLETE','TIMEOUT']]
    sigs=collections.defaultdict(set)
    for r in allrows:
        path=GRAPHS/r['graph']; assert hashlib.sha256(path.read_bytes()).hexdigest()==r['sha256']
        if complete(r):
            h=r['histogram'];assert ref[r['graph']]==h
            n,m=int(r['n']),int(r['m']);cs=list(map(int,h.split(';')))
            assert len(cs)==n+1 and cs[:3]==[1,n,m]
            assert hashlib.sha256(h.encode()).hexdigest()==r['histogram_sha256']
            sigs[r['graph'],r['budget'],r['order']].add(r['support_signature'])
    assert all(len(s)==1 for s in sigs.values()),{k:s for k,s in sigs.items() if len(s)!=1}
    block={r['graph']:{} for r in scr}
    for r in scr:
        assert cfg(r) not in block[r['graph']]
        block[r['graph']][cfg(r)]=r
    configsets=[('Support selectors',[(o,'degree','input') for o in ORDERS],ORDERS),
                ('Pivot policies',[('clique3',p,'input') for p in PIVOTS],PIVOTS),
                ('Vertex layouts',[('clique3','degree',l) for l in LAYOUTS],LAYOUTS)]
    core=[g for g,_,_ in CORE]
    coreblock=[g for g in core if g in block]
    allgraphs=coreblock+[g for g in block if g not in coreblock]
    rows=[]
    for r in allrows:
        base=block[r['graph']].get(BASE);z=dict(r)
        for f in ['wall_ms','cpu_ms','nodes','direct_states','transform_visits']:
            if complete(base) and complete(r) and float(r[f])>0:
                z['baseline_over_'+f]=f'{float(base[f])/float(r[f]):.6f}'
            else:z['baseline_over_'+f]=''
        rows.append(z)
    with (D/'all_trials_normalized.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    lines=['# Support selection, vertex ordering and pivot policy: 600-second ablation','',
          '## Experimental design','',
          'Five support selectors, four pivot policies, and four vertex layouts were evaluated one factor at a time around the fixed baseline (clique3, degree pivot, input order). The 13 core graphs each use the same support budget across configurations; the two larger extension graphs have selected configurations only. All runs are single-threaded, pinned to a logical CPU, with an external 600 s whole-process wall limit. Multiple independent trials run concurrently. CPU times (user+system) are used for comparisons; wall times, RSS, raw histograms and exact work counters are also retained. CPU time does not remove shared-cache/bandwidth, frequency or host effects. TO is a censored timeout, not a 600-second completion.','',
          'A single screening run is not evidence of statistical significance; later selected repeats are reported separately, and per-graph minima are retrospectively selected. All completed histograms were checked against the prior, independently verified results; support signatures are constant across layout/pivot changes at fixed graph and selector.','',
          f'**Screening:** {len(scr)} trials across {len(block)} graphs, {sum(complete(r) for r in scr)} completed, {sum(r["status"]=="TIMEOUT" for r in scr)} timeouts. **Repetitions:** {len(rep)} additional trials.','',
          '## Policy definitions','',
          '- clique3: construct exterior greedily by minimizing newly formed cliques of sizes 1–4 (ties degree then original ID).',
          '- high, low: choose support by decreasing or increasing residual degree. peel: min-residual-degree peeling until the budget remains.',
          '- coloring selector: deterministic greedy DSATUR independent color classes, largest first, subset-sum packing of whole classes into the budget, splitting at most one class.',
          '- degree: conventional maximum residual degree (maximize number of neighbors, minimize number of hold branches).',
          '- support-tie: same primary criterion, ties prefer full compatibility with current support mask, then larger compatibility.',
          '- optional-cost: let H = # nonneighbor hold children, q = count of partial optional pivots on the current path, A = feasible support mask. Minimize (H+1) times 2 if q < |A| and pivot compatibility is partial, otherwise H+1. Ties prefer larger residual degree, full compatibility, then larger coverage.',
          '- hold-cost: minimize 2H + # universally compatible hold children + [pivot is partial]; ties as above. Heuristic: partial holds shrink the support mask and may be cheaper.',
          '- degeneracy and reverse-degeneracy: relabel the input by min-degree peeling or its reverse; coloring layout groups DSATUR classes. Original IDs break selector ties and preserve support-bit ordering, so support blocks do not change under layout. Layout changes pivot ties, hold branch ordering and direct optional-vertex order.','']
    for title,configs,labels in configsets:
        lines+=['## '+title, '', 'Whole-process CPU time in seconds (all completed screening configurations).', '']
        body=[]
        for g in allgraphs:
            if not any(c in block[g] for c in configs[1:]):continue
            base=block[g].get(BASE)
            body.append([pretty(g),base['budget'] if base else next(iter(block[g].values()))['budget'],*[seconds(block[g].get(c)) for c in configs]])
        lines += [table(['Graph','k',*labels],body),'','Matched core comparisons against the baseline (completed pairs only; timeout counts separate):','']
        agg=[]
        for c,label in zip(configs[1:],labels[1:]):
            pairs=[(block[g].get(BASE),block[g].get(c)) for g in coreblock]
            gains=[ratio(a,b) for a,b in pairs if complete(a) and complete(b)]
            v=[b for a,b in pairs if b is not None]
            agg.append([label,len(v),len(gains),sum(x>1.10 for x in gains),sum(x<1/1.10 for x in gains),
                        f'{math.exp(statistics.mean(math.log(x) for x in gains)):.3f}x' if gains else '—',
                        f'{statistics.median(gains):.3f}x' if gains else '—',sum(b['status']=='TIMEOUT' for b in v)])
        lines+=[table(['Policy','Trials','Complete pairs','>1.1x faster','>1.1x slower','Geomean speedup','Median speedup','TO'],agg),'']
    lines+=['## Selected per-graph winners (screening only)','',
            'CPU speedup = baseline CPU time divided by measured CPU time of the best observed configuration in that factor. Ratios near one should not be overinterpreted. A timed-out baseline provides no exact CPU-time speedup.','']
    body=[]
    for g in allgraphs:
        base=block[g].get(BASE)
        if not complete(base):continue
        row=[pretty(g),seconds(base)]
        for title,configs,labels in configsets:
            pairs=[(l,block[g].get(c)) for c,l in zip(configs,labels)]
            v=[(l,r) for l,r in pairs if complete(r)]
            if not v:row.append('—');continue
            l,r=min(v,key=lambda p:float(p[1]['cpu_ms']))
            row.append(f'{l} ({ratio(base,r):.2f}x)')
        body.append(row)
    lines+=[table(['Graph','Baseline CPU(s)','Best support','Best pivot','Best layout'],body),'']
    if rep:
        lines+=['## Targeted repeat experiments','',
                'Each comparison uses fresh paired sequential runs on the same assigned CPU, with three repetitions when completed. Independent graph lanes can still overlap; these are not fully isolated measurements. Ratios use medians of completed runs only; timeout counts are shown.','']
        groups=collections.defaultdict(list)
        for r in rep:groups[(r['graph'],r['order'],r['pivot'],r['layout'])].append(r)
        body=[]
        for key,rs in groups.items():
            cs=[r for r in rs if complete(r)]
            vals=[float(r['cpu_ms'])/1000 for r in cs];wall=[float(r['wall_ms'])/1000 for r in cs]
            body.append([pretty(key[0]),*key[1:],len(cs),sum(r['status']=='TIMEOUT' for r in rs),
                        f'{statistics.median(vals):.3f} [{min(vals):.3f}, {max(vals):.3f}]' if vals else '—',
                        f'{statistics.median(wall):.3f}' if wall else '—',
                        cs[0]['nodes'] if cs else '—'])
        lines+=[table(['Graph','Support','Pivot','Layout','Complete','TO','CPU median [min,max] (s)','Wall median (s)','SCT nodes'],body),'']
    lines+=['## Reproducibility','',
            'Build: python scripts/benchmark_ordering.py --build --cap 600 --plan full. The complete original graph files are provided in the earlier research artifact; the original benchmark references are required for exact validation. Run python scripts/test_ordering.py for seeded brute-force/multiword checks; run python scripts/analyze_ordering.py to regenerate the tables. The CSV includes all histograms and provenance hashes. Timing comparisons are exploratory, not proof of universal speedup or statistical significance.','']
    (D/'report.md').write_text('\n'.join(lines))
    (D/'audit.txt').write_text(f'PASS {len(allrows)} trial records; {sum(complete(r) for r in allrows)} completed exact histograms; {sum(r["status"]=="TIMEOUT" for r in allrows)} genuine timeout records; all input SHA-256 hashes and support signatures matched.\n')
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    import numpy as np
    from matplotlib.colors import TwoSlopeNorm
    alt=[(o,'degree','input') for o in ORDERS[1:]]+[('clique3',p,'input') for p in PIVOTS[1:]]+[('clique3','degree',l) for l in LAYOUTS[1:]]
    labels=ORDERS[1:]+PIVOTS[1:]+['degeneracy','reverse deg.','color layout']
    M=np.full((len(allgraphs),len(alt)),np.nan);cells={}
    for i,g in enumerate(allgraphs):
        for j,c in enumerate(alt):
            b,r=block[g].get(BASE),block[g].get(c)
            if r and r['status']=='TIMEOUT':cells[i,j]='TO'
            elif complete(b) and complete(r):
                x=ratio(b,r);M[i,j]=max(-3,min(3,math.log2(x)));cells[i,j]=f'{x:.2f}×'
            else:cells[i,j]='–'
    fig,ax=plt.subplots(figsize=(13,8.0))
    cmap=plt.get_cmap('RdYlGn').copy();cmap.set_bad('#e5e7eb')
    im=ax.imshow(np.ma.masked_invalid(M),cmap=cmap,norm=TwoSlopeNorm(vmin=-3,vcenter=0,vmax=3),aspect='auto')
    ax.set_xticks(range(len(labels)),labels,rotation=35,ha='right');ax.set_yticks(range(len(allgraphs)),[pretty(g) for g in allgraphs])
    for (i,j),s in cells.items():
        color='white' if not np.isnan(M[i,j]) and abs(M[i,j])>2.1 else '#172033'
        ax.text(j,i,s,ha='center',va='center',fontsize=8,color=color)
    for x in [3.5,6.5]:ax.axvline(x,color='white',linewidth=3)
    ax.set_title('Ordering and pivot policy ablation — CPU-time speedup over clique3 / degree / input',pad=19)
    cb=fig.colorbar(im,ax=ax,shrink=.75,ticks=[-3,-2,-1,0,1,2,3])
    cb.ax.set_yticklabels(['≤0.125×','0.25×','0.5×','1×','2×','4×','≥8×']);cb.set_label('Speedup (baseline / variant)')
    fig.text(.10,.012,'Single-run screening; 600 s wall cap. TO = timed out; – = no trial or no completed baseline. Colors clipped at 1/8× and 8×.',fontsize=9)
    fig.tight_layout(rect=(0,.04,1,1))
    fig.savefig(D/'speedup_heatmap.png',dpi=180);plt.close(fig)
    print((D/'audit.txt').read_text())
if __name__=='__main__':run()
