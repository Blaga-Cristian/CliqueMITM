#!/usr/bin/env python3
"""Paired, randomized sequential repeats at fixed graph and CPU assignment."""
import argparse,csv,json,threading,random,statistics
from pathlib import Path
from benchmark_ordering import run_job,known_histograms,make_job,FIELDS,RESULTS
def execute(lanes,output,cap):
    refs=known_histograms()
    lock=threading.Lock();rows=[]
    with output.open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=FIELDS);writer.writeheader();f.flush()
        def worker(lane):
            g,cpu,k=lane['graph'],lane['cpu'],lane['budget'];mode=lane.get('phase','repeat')
            rng=random.Random(921771+cpu)
            for rep in range(1,lane['reps']+1):
                configs=list(lane['configs']);rng.shuffle(configs)
                for c in configs:
                    job=make_job(g,k,c,mode,rep)
                    if lane.get('lookahead_binary'):job['lookahead_binary']=True
                    row=run_job(job,cpu,cap,refs)
                    with lock:
                        writer.writerow(row);f.flush();rows.append(row)
                        print(g,c,rep,row['status'],row.get('wall_ms'),row.get('cpu_ms'),flush=True)
        lanes_by_cpu={}
        for lane in lanes:lanes_by_cpu.setdefault(lane['cpu'],[]).append(lane)
        def run_lane_group(group):
            for lane in group:worker(lane)
        ts=[threading.Thread(target=run_lane_group,args=(group,)) for group in lanes_by_cpu.values()]
        for t in ts:t.start()
        for t in ts:t.join()
    print('Completed repeats:',len(rows),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--plan',required=True)
    p.add_argument('--cap',type=float,default=600)
    p.add_argument('--output',default='ordering600/repeats.csv')
    a=p.parse_args()
    execute(json.loads(Path(a.plan).read_text()),RESULTS/a.output,a.cap)
