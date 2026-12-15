#!/usr/bin/env python3
"""Measure structure of selected support blocks without running the SCT."""
import csv, subprocess, argparse
from benchmark_ordering import ROOT, GRAPHS, RESULTS, CORE, ORDERS
def main():
    p=argparse.ArgumentParser()
    p.add_argument('--build',action='store_true')
    a=p.parse_args()
    if a.build:
        for wide in (False,True):
            exe='describe_support'+('_wide' if wide else '')
            subprocess.run(['g++','-std=c++20','-O3','-march=native',*(['-DDESCRIBE_WIDE'] if wide else []),str(ROOT/'src/describe_support.cpp'),'-o',str(ROOT/'build'/exe)],check=True)
    graphs=CORE+[('moon_81_shuffle_62026.edges',24,0),('dimacs_brock200_1.edges',16,0)]
    keys=['block','remaining_n','support_n','exterior_n','support_m','support_cliques_including_empty','exterior_m','cross_m','universal_exterior','incompatible_exterior','distinct_cross_masks','support_signature','support_ids']
    f=RESULTS/'ordering600/support_structure.csv'
    with f.open('w',newline='') as file:
        w=csv.writer(file);w.writerow(['graph','budget','order',*keys])
        for g,k,_ in graphs:
            n=int((GRAPHS/g).read_text().split()[0])
            binary=ROOT/'build'/('describe_support_wide' if n>120 else 'describe_support')
            for selector in ORDERS:
                out=subprocess.check_output([str(binary),str(GRAPHS/g),str(k),selector],text=True,timeout=60)
                for line in out.splitlines():w.writerow([g,k,selector,*line.split(',')])
    print(f'Wrote {f}')
if __name__=='__main__':main()
