#!/usr/bin/env python3
"""Matched 600s support selector / vertex layout / pivot policy ablation.
All processes are single-threaded; independent trials execute on pinned CPUs.
Censored records retain measured wall/CPU time and RSS, not partial histograms.
"""
from pathlib import Path
import argparse, csv, hashlib, subprocess, re, threading, queue, os, time, collections, json, statistics, random, math
from benchmark_journal import verify
ROOT=Path(__file__).resolve().parents[1]
RESULTS=ROOT/'results'
GRAPHS=ROOT/'data/graphs'
ORDERS=['clique3','high','low','peel','coloring']
PIVOTS=['degree','support-tie','optional-cost','hold-cost']
LAYOUTS=['input','degeneracy','reverse-degeneracy','coloring']
BASE=('clique3','degree','input')
SEED=62026
FIELDS=['phase','graph','n','m','sha256','engine','solver','budget','order','pivot','layout','repetition','cpu_id','cap_seconds','status','wall_ms','cpu_ms','peak_rss_kib','solver_ms','nodes','leaves','blocks','dp_states','direct_states','transform_visits','direct_leaves','transform_leaves','shortcut_leaves','selection_ms','dp_ms','dfs_ms','support_signature','omega','cliques_total','histogram','histogram_sha256','verified','diagnostic']
# Main graphs span different regimes; budget fixed across all settings of each graph.
CORE=[
 ('dimacs_brock200_4.edges',16,70),
 ('dimacs_hamming8-4.edges',16,80),
 ('ER100_p88_s88100.edges',20,90),
 ('rand_85_093_9301.edges',20,50),
 ('ER120_p80_s80120.edges',20,40),
 ('moon_69_shuffle_11.edges',20,95),
 ('dimacs_brock200_3.edges',16,35),
 ('dimacs_keller4.edges',16,15),
 ('dimacs_hamming6-2.edges',12,10),
 ('dimacs_johnson16-2-4.edges',12,12),
 ('dimacs_MANN_a9.edges',12,5),
 ('enron_top_degree_256.edges',12,3),
 ('adv_optional_independent_b20_r4.edges',12,2),
]
def build():
    (ROOT/'build').mkdir(exist_ok=True)
    for wide in (False,True):
        source=ROOT/'src'/('pivot_mitm_ordering'+('_wide' if wide else '')+'.cpp')
        for lookahead in (False,True):
            name='pivot_mitm_ordering'+('_lookahead' if lookahead else '')+('_wide' if wide else '')
            flags=['-DENABLE_FILTERED_LOOKAHEAD'] if lookahead else []
            subprocess.run(['g++','-std=c++20','-O3','-march=native',*flags,str(source),'-o',str(ROOT/'build'/name)],check=True)
    subprocess.run(['gcc','-O2',str(ROOT/'scripts/measure_process_ordering.c'),'-o',str(ROOT/'build/measure_process_ordering')],check=True)
def known_histograms():
    refs={}
    for f in [RESULTS/'journal600_summary.csv',RESULTS/'Pivoter_Large_Graph_Benchmark_120s.csv',RESULTS/'Pivoter_Adversarial_Optional_Benchmark.csv',RESULTS/'pivot_mitm_hard.csv']:
        for r in csv.DictReader(f.open()):
            if r.get('status')=='COMPLETE' and r.get('histogram'):
                g=r['graph']; h=r['histogram']
                if g in refs: assert refs[g]==h,(g,f)
                refs[g]=h
    return refs
def make_job(g,k,c,phase='main',rep=1,priority=1):
    return {'graph':g,'budget':k,'order':c[0],'pivot':c[1],'layout':c[2],'phase':phase,'repetition':rep,'priority':priority}
def jobs(full=True):
    # Expensive extensions launched at the beginning. All 5 selectors and four
    # pivot policies are covered in the core; extreme instances are targeted.
    hard=[
        make_job('moon_81_shuffle_62026.edges',24,('clique3','degree','input'),'large',priority=1000),
        make_job('moon_81_shuffle_62026.edges',24,('coloring','degree','input'),'large',priority=1000),
        make_job('moon_81_shuffle_62026.edges',24,('peel','degree','input'),'large',priority=1000),
        make_job('dimacs_brock200_1.edges',16,BASE,'large',priority=1000),
        make_job('dimacs_brock200_1.edges',16,('clique3','support-tie','input'),'large',priority=1000),
        make_job('dimacs_brock200_1.edges',16,('clique3','hold-cost','input'),'large',priority=1000),
    ]
    configs=[(o,'degree','input') for o in ORDERS]+[('clique3',p,'input') for p in PIVOTS[1:]]+[('clique3','degree',l) for l in LAYOUTS[1:]]
    rng=random.Random(SEED)
    current=[make_job(g,k,c,priority=weight) for g,k,weight in CORE for c in configs]
    # Stable randomized tie order, interleaved by predicted graph cost.
    rng.shuffle(current);current.sort(key=lambda j:j['priority'],reverse=True)
    return hard+current if full else current
def run_job(j,cpu,cap,refs):
    path=GRAPHS/j['graph']
    n,m=map(int,path.read_text().splitlines()[0].split())
    engine='pivot_mitm_ordering'+('_lookahead' if j.get('lookahead_binary',False) else '')+('_wide' if n>120 else '')
    row={k:v for k,v in j.items() if k not in ('priority','lookahead_binary')}
    row.update(n=n,m=m,sha256=hashlib.sha256(path.read_bytes()).hexdigest(),engine=engine,solver='adaptive',cpu_id=cpu,cap_seconds=cap)
    cmd=['taskset','-c',str(cpu),str(ROOT/'build/measure_process_ordering'),str(cap),str(ROOT/'build'/engine),str(path),'--mode','adaptive','--budget',str(j['budget']),'--order',j['order'],'--pivot',j['pivot'],'--layout',j['layout'],'--seconds','0','--node-limit','0']
    proc=subprocess.run(cmd,cwd=ROOT,text=True,capture_output=True,timeout=cap+10)
    r=re.search(r'MEASURE wall_ms=([\d.]+) rss_kib=(\d+) timeout=(\d+) cpu_ms=([\d.]+)',proc.stderr)
    if not r:
        row.update(status='ERROR',diagnostic=proc.stderr[-500:]);return row
    row.update(status='TIMEOUT' if r[3]=='1' else 'exit',wall_ms=round(float(r[1]),3),cpu_ms=round(float(r[4]),3),peak_rss_kib=int(r[2]),diagnostic=proc.stderr[:r.start()].strip()[-300:])
    if row['status']=='TIMEOUT':return row
    if proc.returncode!=0:
        row.update(status='ERROR',diagnostic=row['diagnostic']+f' exit={proc.returncode} '+proc.stdout[-200:]);return row
    try:
        out=proc.stdout
        assert 'status=COMPLETE' in out,out
        h=list(map(int,re.search(r'counts=([\d,]+)',out)[1].split(',')))
        assert len(h)==n+1 and h[:3]==[1,n,m],(j,h[:3])
        for f in ['nodes','leaves','blocks','dp_states','direct_states','transform_visits','direct_leaves','transform_leaves','shortcut_leaves','selection_ms','dp_ms','dfs_ms','support_signature']:
            row[f]=re.search(r'(?<![\w])'+f+r'=([\d.]+)',out)[1]
        row['solver_ms']=float(re.search(r'\bms=([\d.]+)',out)[1])
        row.update(status='COMPLETE',omega=max(i for i,c in enumerate(h) if c),cliques_total=sum(h),histogram=';'.join(map(str,h)))
        row['histogram_sha256']=hashlib.sha256(row['histogram'].encode()).hexdigest()
        verify(row,refs)
        assert j['graph'] in refs and row['histogram']==refs[j['graph']]
    except Exception as e:
        row.update(status='VALIDATION_ERROR',diagnostic=str(e)+' '+proc.stdout[-200:])
    return row
def execute(joblist,output,cap,cpus):
    refs=known_histograms()
    # Independently verified previous histograms for all tested graphs.
    assert all(j['graph'] in refs for j in joblist), sorted(set(j['graph'] for j in joblist if j['graph'] not in refs))
    q=queue.Queue()
    for j in joblist:q.put(j)
    lock=threading.Lock(); done=0
    output.parent.mkdir(exist_ok=True,parents=True)
    print(f'Launching {len(joblist)} trials on CPUs {cpus}, cap {cap}s',flush=True)
    with output.open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=FIELDS);writer.writeheader();f.flush()
        def worker(cpu):
            nonlocal done
            while True:
                try:j=q.get_nowait()
                except queue.Empty:return
                t=time.time()
                try:r=run_job(j,cpu,cap,refs)
                except Exception as e:
                    r={k:v for k,v in j.items() if k!='priority'};r.update(status='ERROR',cpu_id=cpu,cap_seconds=cap,diagnostic=repr(e))
                with lock:
                    writer.writerow(r);f.flush();done+=1
                    print(f"{done:3}/{len(joblist)} {r['graph']:35} {r['order']:9} {r['pivot']:13} {r['layout']:18} {r['status']:18} {float(r.get('wall_ms',0))/1000:8.3f}s wall {float(r.get('cpu_ms',0))/1000:8.3f}s CPU",flush=True)
                q.task_done()
        ts=[threading.Thread(target=worker,args=(c,)) for c in cpus]
        for t in ts:t.start()
        for t in ts:t.join()
    print('All trials finished',flush=True)
def main():
    p=argparse.ArgumentParser()
    p.add_argument('--build',action='store_true')
    p.add_argument('--cap',type=float,default=600)
    p.add_argument('--output',default='ordering600/screen.csv')
    p.add_argument('--cpus',type=int,nargs='+',default=sorted(os.sched_getaffinity(0)))
    p.add_argument('--plan',choices=['full','core','small','repeats'],default='full')
    p.add_argument('--jobs-json',help='JSON file containing explicit job records')
    args=p.parse_args()
    if args.build:build()
    if args.jobs_json:js=json.loads(Path(args.jobs_json).read_text())
    elif args.plan=='small':js=[j for j in jobs(False) if j['graph'] in ['dimacs_MANN_a9.edges','adv_optional_independent_b20_r4.edges']]
    elif args.plan=='repeats':
        raise ValueError('Specify --jobs-json for selected repetitions')
    else:js=jobs(args.plan=='full')
    execute(js,RESULTS/args.output,args.cap,args.cpus)
if __name__=='__main__':main()
