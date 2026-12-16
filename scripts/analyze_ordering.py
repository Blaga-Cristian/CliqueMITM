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
    rep=[]
    for fname in ['repeats.csv','lookahead.csv','factorial.csv']:
        if (D/fname).exists():rep+=read(D/fname)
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
    struct=read(D/'support_structure.csv')
    lastsig={(r['graph'],r['budget'],r['order']):r['support_signature'] for r in struct}
    for key,ss in sigs.items():assert ss=={lastsig[key]},(key,ss,lastsig[key])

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
            if r['phase'] in ['main','large'] and complete(base) and complete(r) and float(r[f])>0:
                z['screen_baseline_over_'+f]=f'{float(base[f])/float(r[f]):.6f}'
            else:z['screen_baseline_over_'+f]=''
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
        if any(r['phase']=='lookahead' for r in rep):
            lines+=['## Additional filtered-lookahead pivot hypothesis','', 'The experimental binary estimates, for every potential hold vertex w, z(w) = |C ∩ N(w) ∩ any[A ∩ N_B(w)]| before excluding earlier siblings. A hold is weighted 1, plus 1 if z ≥ |C|/4, plus 2 if z ≥ |C|/2, plus 4 if z ≥ 3|C|/4. The score is twice the summed weights of nonneighbor holds plus one for a partial optional pivot. For |C| < 8, singleton compatibility, or all-universal candidates, it falls back to degree. The experimental binary additionally skips support-aware scoring whenever all candidate vertices are universally compatible, the active support is a singleton, or only one candidate remains. Those fast paths preserve the policy decisions. Both degree and filtered-lookahead use this same experimental binary; these pairs do not enter the main-policy aggregates.','']
        if (D/'lookahead_plan.json').exists():
            import json
            plan=json.loads((D/'lookahead_plan.json').read_text())
            pilot=[r for r in rep if r['phase']=='lookahead']
            if len(pilot)<24:
                lines += [f'The additional lookahead pilot was stopped after {len(pilot)} of 24 planned runs to avoid extending the completed main campaign. Canceled/unstarted runs are not timeouts and are not represented in the CSV. Only compare fully matched repetitions within this binary; incomplete group medians are descriptive, not matched speedups. The macro build has different timing behavior even for degree pivoting, so do not compare its raw timings with the primary executable.', '']
        lines+=['## Targeted repeat experiments','',
                'Each comparison uses fresh paired sequential runs on the same assigned CPU, with two, three, or five repetitions as specified in the deposited lane plans. Primary and pilot graph lanes can still overlap; the factorial phase instead runs all 56 executions sequentially on one pinned logical CPU. Neither design guarantees an exclusive physical host. Ratios use medians of completed runs only; timeout counts are shown.','']
        groups=collections.defaultdict(list)
        for r in rep:groups[(r['phase'],r['graph'],r['order'],r['pivot'],r['layout'],r['engine'])].append(r)
        body=[]
        for key,rs in groups.items():
            cs=[r for r in rs if complete(r)]
            vals=[float(r['cpu_ms'])/1000 for r in cs];wall=[float(r['wall_ms'])/1000 for r in cs]
            body.append([key[0],pretty(key[1]),*key[2:5],len(cs),sum(r['status']=='TIMEOUT' for r in rs),
                        f'{statistics.median(vals):.3f} [{min(vals):.3f}, {max(vals):.3f}]' if vals else '—',
                        f'{statistics.median(wall):.3f}' if wall else '—',
                        cs[0]['nodes'] if cs else '—'])
        lines+=[table(['Phase','Graph','Support','Pivot','Layout','Complete','TO','CPU median [min,max] (s)','Wall median (s)','SCT nodes'],body),'']
    lines+=['## Structural diagnostics','',
        'The support structure was recomputed independently of the exterior SCT in a diagnostic executable. First-block counts below include the empty clique. A low support clique count alone does not ensure fast evaluation: the number of universally compatible exterior vertices and cross-mask distribution also matter. The recorded support signatures match the exact benchmark records.','']
    body=[]
    for g in ['ER100_p88_s88100.edges','rand_85_093_9301.edges','moon_69_shuffle_11.edges','moon_81_shuffle_62026.edges']:
        for r in struct:
            if r['graph']==g and r['block']=='1':
                n=int(r['support_n']);u=int(r['exterior_n'])
                body.append([pretty(g),r['order'],r['support_cliques_including_empty'],f"{int(r['support_m'])/(n*(n-1)/2):.3f}",f"{r['universal_exterior']}/{u}",r['distinct_cross_masks']])
    lines+=[table(['Graph','Selector','Support cliques','Support density','Universal exterior','Distinct cross masks'],body),'']
    primary=[r for r in rep if r['phase']=='repeat']
    if len(primary)==59:
        lines+=['## Interpretation and follow-up recommendations','',
          '- The repeated ER100 trials favor both low-degree support selection (24.990 s versus 12.938 s; 1.93x) and optional-cost pivoting with clique3 (14.694 s; 1.70x). Combining the two was slower (14.418 s) than low-degree support selection alone: improvements do not necessarily compose. The same optional-cost policy lowered ER85 CPU median from 9.526 to 7.242 s (1.32x).',
          '- ER100 screening illustrates why the smallest SCT is the wrong optimization target: optional-cost increases SCT nodes from 20,670,657 to 29,940,124, but reduces direct states from 1,053,511,108 to 555,673,397 and transform visits from 130,642,760 to 17,253,211. The changed pivot affects the cost of the leaf kernel, not just branching.',
          '- Coloring is particularly promising where large independent classes align with support structure. Moon–Moser 81: clique3 and coloring have identical SCT counts, and each first support block has 65,536 cliques including empty; the first peeled block has 16,777,216. The former both finish in about 130 s wall and the latter times out. Coloring selection takes 0.141 ms versus 3.685 ms for clique3 on that instance, but total solve times are effectively tied.',
          '- Coloring is not a universal improvement. ER85 coloring is roughly 3.80x slower than clique3 in screening despite fewer first-block support cliques; clique3 preserves more universally compatible exterior vertices. Conversely, repeated coloring trials yield about 1.68x, 4.01x and 5.77x median speedup on Johnson16-2-4, Enron induced 256 and the optional-chain adversarial graph respectively (the last two are small absolute runtimes).',
          '- On the tested Hamming8-4 instance, peeling reduces the repeated CPU median from 14.581 to 11.369 s (1.28x). All three high/low/peel permutations tested on Moon–Moser 69 time out, whereas clique3 and coloring complete.',
          '- Keep conventional degree pivoting as a safe fallback: on Brock200_1, support-tie and hold-cost are about 1.81x and 1.92x slower than degree respectively (single screening). The median core speedups for support-tie, optional-cost and hold-cost are 1.164x, 1.042x and 0.876x. Degeneracy layouts are moderately beneficial in screening, but not consistently; the separate factorial phase tests their interaction with coloring and optional-cost.',
          '- Next research direction: estimate the total cost of the leaf kernels using the feasible support mask, partially compatible optional pivots, and empirical direct/transform state counts. Use this model to adapt support blocks and pivoting; tune on training graphs and evaluate on disjoint test instances. The present experiments are hypothesis-generating, not final journal-grade confidence intervals.','']
    lines+=['## Reproducibility','',
            'Build: python scripts/benchmark_ordering.py --build --cap 600 --plan full. The complete original graph files and reference histograms are included in the repository artifact. Run python scripts/test_ordering.py and python scripts/test_lookahead.py for seeded brute-force/multiword checks; run python scripts/support_structure.py --build to regenerate block diagnostics, and python scripts/analyze_ordering.py to regenerate the tables. The CSV includes all histograms and provenance hashes. Timing comparisons are exploratory, not proof of universal speedup or statistical significance.','']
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
