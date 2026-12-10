#!/usr/bin/env python3
"""Sequential, matched-process benchmarking of the hybrid and existing solvers."""
import argparse, csv, hashlib, json, math, os, re, resource, statistics, subprocess, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PIVOTER = ROOT.parent / "Pivoter"
GRAPHS = ROOT / "data" / "graphs"
RESULTS = ROOT / "results"
FIELDS = ["engine","omega","cliques_total","graph","n","m","sha256","solver","budget","order","repetition","cap_seconds",
          "status","wall_ms","peak_rss_kib","solver_ms","nodes","leaves","blocks","dp_states",
          "direct_states","transform_visits","direct_leaves","transform_leaves","shortcut_leaves",
          "selection_ms","dp_ms","dfs_ms","histogram","histogram_sha256","verified","diagnostic"]

def compile_all():
    (ROOT/"build").mkdir(exist_ok=True)
    for name in ("pivot_mitm","pivot_mitm_wide","block_mitm_compact"):
        subprocess.run(["g++","-std=c++20","-O3","-march=native",str(ROOT/"src"/(name+".cpp")),
                        "-o",str(ROOT/"build"/name)],check=True)
    subprocess.run(["gcc","-O2",str(ROOT/"scripts"/"measure_process.c"),"-o",str(ROOT/"build"/"measure_process")],check=True)
    # The supplied implementation and original makefile retain their flags.
    subprocess.run(["make","-j4"],cwd=PIVOTER,check=True)

def run(graph, solver, k, order, cap, rep):
    n,m=map(int,graph.read_text().splitlines()[0].split())
    row=dict(graph=graph.name,n=n,m=m,sha256=hashlib.sha256(graph.read_bytes()).hexdigest(),
             solver=solver,budget=k,order=order,repetition=rep,cap_seconds=cap)
    # Internal timing is disabled in this benchmark; enforce the same external
    # whole-process wall timeout for every executable.
    if solver=="official":
        row["engine"]="reference_pivoter"
        cmd=[str(PIVOTER/"bin"/"degeneracy_cliques"),"-i",str(graph),"-t","A","-k","0","-d","0"]
        cwd=PIVOTER
    elif solver=="block":
        row["engine"]="block_mitm_compact"
        cmd=[str(ROOT/"build"/"block_mitm_compact"),str(graph),"--budget",str(k),
             "--order",order,"--seconds","0","--node-limit","0"]
        cwd=ROOT
    else:
        engine = "pivot_mitm_wide" if n>120 else "pivot_mitm"
        row["engine"]=engine
        cmd=[str(ROOT/"build"/engine),str(graph),"--mode",solver,"--budget",str(max(1,k)),
             "--order",order,"--seconds","0","--node-limit","0"]
        cwd=ROOT
    proc=subprocess.run([str(ROOT/"build"/"measure_process"),str(cap),*cmd],
                        cwd=cwd,text=True,capture_output=True,timeout=cap+5)
    measurement=re.search(r"MEASURE wall_ms=([\d.]+) rss_kib=(\d+) timeout=(\d+)",proc.stderr)
    assert measurement, proc.stderr
    row.update(status="TIMEOUT" if measurement[3]=="1" else "exit",
               wall_ms=round(float(measurement[1]),3),peak_rss_kib=int(measurement[2]),
               diagnostic=proc.stderr[:measurement.start()].strip()[-300:])
    out=proc.stdout
    if row["status"]=="TIMEOUT": return row
    if proc.returncode!=0:
        row["status"]="ERROR"; row["diagnostic"]+=f" exit={proc.returncode} {out[-200:]}"; return row
    try:
        if solver=="official":
            counts=[0]*(n+1)
            matches=re.findall(r"^\s*(\d+)\s*,\s*(\d+)(?:\.(\d+))?\s*$",out,re.M)
            assert matches
            for i,c,dec in matches:
                assert not dec or set(dec)=={"0"}
                counts[int(i)]=int(c)
            timing=re.search(r"time,nCalls[^\n]*\n([\d.]+),([\d.]+),",out)
            if timing:
                row["solver_ms"]=float(timing[1])*1000
                row["nodes"]=int(float(timing[2]))
        else:
            assert "status=COMPLETE" in out,out
            counts=list(map(int,re.search(r"counts=([\d,]+)",out)[1].split(",")))
            for f in FIELDS:
                match=re.search(r"(?<![\w])"+f+r"=([\d.]+)",out)
                if match and f not in ("n","m","budget"): row[f]=match[1]
            row["solver_ms"]=float(re.search(r"\bms=([\d.]+)",out)[1])
        assert len(counts)==n+1 and counts[:3]==[1,n,m]
        row["omega"]=max(i for i,c in enumerate(counts) if c)
        row["cliques_total"]=sum(counts)
        row.update(status="COMPLETE",histogram=";".join(map(str,counts)))
        row["histogram_sha256"]=hashlib.sha256(row["histogram"].encode()).hexdigest()
    except Exception as e:
        row.update(status="PARSE_ERROR",diagnostic=f"{e} {out[-500:]}")
    return row

def verify(row, refs):
    if row["status"]!="COMPLETE": return
    g=row["graph"]; h=row["histogram"]
    if g in refs:
        if refs[g]!=h: 
            row["verified"]="MISMATCH"
            raise RuntimeError(f"Histogram mismatch {g} {row['solver']} {row['budget']}")
        row["verified"]="MATCH"
    else:
        refs[g]=h; row["verified"]="REFERENCE_FOR_CROSS_CHECK"
    if g.startswith("dimacs_"):
        optima={"MANN_a9":16,"brock200_1":21,"brock200_2":12,"brock200_3":15,"brock200_4":17,
                "c-fat200-1":12,"c-fat200-2":24,"c-fat200-5":58,"hamming6-2":32,"hamming6-4":4,"hamming8-4":16,
                "johnson8-2-4":4,"johnson8-4-4":14,"johnson16-2-4":8,"keller4":11}
        name=g.removeprefix("dimacs_").removesuffix(".edges")
        assert int(row["omega"])==optima[name], (g,row["omega"],optima[name])
        row["verified"] += "+PUBLISHED_OMEGA_MATCH"
    if g.startswith("moon_") or g.startswith("MM"):
        n=int(row["n"]); r=n//3
        expected=[math.comb(r,i)*3**i if i<=r else 0 for i in range(n+1)]
        assert h==";".join(map(str,expected))
        row["verified"]="CLOSED_FORM_MATCH"
    if g=="rand_85_093_9301.edges":
        prior=list(csv.DictReader((RESULTS/"prior_clique_histogram_85.csv").open()))
        assert all(r["block_mitm"]==r["original_pivoter"] for r in prior)
        expected=[0]*(int(row["n"])+1)
        for r in prior: expected[int(r["clique_size"])]=int(r["block_mitm"])
        assert h==";".join(map(str,expected))
        row["verified"]="PRIOR_HISTOGRAM_MATCH"
    if g=="optional_stress_60.edges":
        expected=json.loads((GRAPHS/"optional_stress_60_expected.json").read_text())
        assert h==";".join(map(str,expected))
        row["verified"]="INDEPENDENT_REFERENCE_MATCH"

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--profile",choices=["screen","repeat","hard"],default="screen")
    parser.add_argument("--cap",type=float,default=10)
    parser.add_argument("--reps",type=int,default=1)
    parser.add_argument("--build",action="store_true")
    parser.add_argument("--out",default=None)
    parser.add_argument("--order",choices=["high","low","peel","clique3"],default="clique3")
    parser.add_argument("--graphs",nargs="+",help="override graph list (filenames in data/graphs)")
    parser.add_argument("--configs",nargs="+",help="override list e.g. pure:0 adaptive:16 block:25")
    args=parser.parse_args()
    if args.build: compile_all()
    small=["MM39_shuffle29.edges","ER40_p94_s11.edges","hamming6-4_constructed.edges","rand_80_70.edges"]
    hard=["moon_69_shuffle_11.edges","rand_85_093_9301.edges"]
    out=RESULTS/(args.out or ("pivot_mitm_"+args.profile+".csv"))
    refs={}
    with out.open("w",newline="") as file:
        w=csv.DictWriter(file,fieldnames=FIELDS); w.writeheader(); file.flush()
        for name in (args.graphs or (small+hard if args.profile=="screen" else small if args.profile=="repeat" else hard)):
            if args.profile=="screen":
                configs=[("pure",0),("pure-root",0),("official",0),
                         ("block",16),("direct",16),("transform",16),("adaptive",16)]
                if name in hard: 
                    configs += [("adaptive",8),("adaptive",12),("adaptive",20),("adaptive",25),("block",25)]
            elif args.profile=="repeat":
                configs=[("pure",0),("official",0),("block",16),("direct",16),("transform",16),("adaptive",16),
                         ("adaptive",8),("adaptive",12)]
            else:
                configs=[("pure",0),("official",0),("block",25),("adaptive",8),("adaptive",12),("adaptive",16),("adaptive",20),("adaptive",25)]
            if args.configs:
                configs=[(c.split(":")[0],int(c.split(":")[1])) for c in args.configs]
            for solver,k in configs:
                for rep in range(1,args.reps+1):
                    row=run(GRAPHS/name,solver,k,args.order,args.cap,rep)
                    verify(row,refs); w.writerow(row); file.flush()
                    print(f"{name:28} {solver:10} k={k:2} run={rep} {row['status']:12} {row['wall_ms']:10.2f} ms  {row['peak_rss_kib']/1024:.1f} MiB",
                          flush=True)
                    if row["status"]!="COMPLETE": break
if __name__=="__main__":
    main()
