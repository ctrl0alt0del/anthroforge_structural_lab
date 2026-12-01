#!/usr/bin/env python3
"""Run a first-pass baseline matrix through the Phase 0 verification harness."""
import argparse,concurrent.futures,json,sys,subprocess,os,csv,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--dataset',type=Path,default=ROOT/'benchmarks/phase0-v2');p.add_argument('--out',type=Path,required=True);p.add_argument('--specimens',nargs='+',default=['rib','femur','scapula','pelvis','curved_tube','bent_plate','branch','ring']);p.add_argument('--methods',nargs='+',choices=['cmcf','voronoi'],default=['cmcf','voronoi']);p.add_argument('--variant',default='baseline');p.add_argument('--jobs',type=int,default=2);a=p.parse_args();a.out=a.out.resolve();a.out.mkdir(parents=True,exist_ok=False);env=os.environ.copy();env.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1');tasks=[(s,m) for m in a.methods for s in a.specimens]
 def run(task):
  s,m=task;o=a.out/m/s;cmd=[sys.executable,str(ROOT/'tools/run_experiment.py'),'--dataset',str(a.dataset.resolve()),'--specimen',s,'--variant',a.variant,'--algorithm',('cMCF+quotient' if m=='cmcf' else 'sampled-Voronoi'),'--version','aflab-phase1-cpu-0.1','--out',str(o),'--parameters',json.dumps({'method':m,'steps':22,'variant':a.variant,'source':'aflab CPU baseline'}),'--timeout','600','--medial','result.ma','--aflab',str(ROOT/'build/aflab'),'--',sys.executable,str(ROOT/'tools/phase1_extract.py'),'--input','{input}','--out','{out}','--method',m,'--graph-exe',str(ROOT/'build/aflab_contract_graph')];r=subprocess.run(cmd,env=env,capture_output=True,text=True);print(f'{m}/{s}: {r.returncode} {r.stdout.strip()} {r.stderr.strip()}',flush=True);return {'method':m,'specimen':s,'variant':a.variant,'returncode':r.returncode,'path':str(o.relative_to(a.out)),**(json.loads((o/'metrics.json').read_text()) if (o/'metrics.json').exists() else {})}
 with concurrent.futures.ThreadPoolExecutor(max_workers=a.jobs) as ex:rows=list(ex.map(run,tasks))
 (a.out/'summary.json').write_text(json.dumps(rows,indent=2)+'\n');keys=['method','specimen','variant','returncode','vertices','edges','faces','components','isolated','free_edges','euler','graph_cycle_rank','graph_endpoints','graph_junctions','outside_vertices','pole_correspondence_coverage','surface_ball_gap_p95','elapsed_seconds','peak_rss_bytes'];
 with (a.out/'summary.csv').open('w') as f:w=csv.DictWriter(f,fieldnames=keys,extrasaction='ignore');w.writeheader();w.writerows(rows)
 return int(any(r['returncode'] for r in rows))
if __name__=='__main__':sys.exit(main())
