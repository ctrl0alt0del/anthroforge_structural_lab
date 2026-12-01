#!/usr/bin/env python3
"""Run an external extractor against a verified benchmark mesh and capture a unique run."""
import argparse,json,os,platform,subprocess,sys,time
from pathlib import Path
from inventory import hash_file,ROOT,resolve
from phase0 import load,weld,stats,distance,transform,write_json
import numpy as np

def inside(root,relative):
    p=(root/relative).resolve()
    if root.resolve() not in p.parents:raise ValueError('path escapes directory')
    return p

def run(a):
    dataset=a.dataset.resolve();m=json.loads((dataset/'manifest.json').read_text());rows=[r for r in m['records'] if r['specimen']==a.specimen and r['variant']==a.variant]
    if len(rows)!=1:raise ValueError('benchmark specimen/variant not found or duplicated')
    r=rows[0];source=inside(dataset,r['path'])
    if hash_file(source)[0]!=r['sha256']:raise ValueError('benchmark hash mismatch')
    if r['kind']=='anatomical' and hash_file(resolve(a.inventory,a.specimen))[0]!=r['source_sha256']:raise ValueError('immutable original mismatch')
    if (not r['topology_test_passed'] or not r.get('embedding_test_passed',False) or r.get('expected_topology_policy')=='break') and not a.allow_failed_input:raise ValueError('benchmark validation failed; explicitly pass --allow-failed-input')
    out=a.out.resolve();out.mkdir(parents=True,exist_ok=False);input_path=out/'input.obj';input_path.write_bytes(source.read_bytes())
    # Use an absolute copy so the extractor cannot write to the benchmark itself by accident.
    # This is isolation by convention, not an execution sandbox.
    command=[x.replace('{input}',str(input_path)).replace('{out}',str(out)) for x in a.command]
    if not command:raise ValueError('missing extractor command')
    manifest={'schema_version':1,'algorithm':a.algorithm,'algorithm_version':a.version,'specimen':a.specimen,'variant':a.variant,'dataset_manifest_sha256':hash_file(dataset/'manifest.json')[0],'input_sha256':r['sha256'],'original_sha256':r['source_sha256'],'parameters':json.loads(a.parameters),'seed':a.seed,'transform_original_to_input':r['transform_original_to_variant'],'inverse_coordinate_transform':r['inverse_coordinate_transform'],'system':platform.platform(),'python':sys.version,'command':command,'status':'running','peak_memory_bytes':None,'note':'peak memory not measured; seed is recorded, pass it in command if backend supports it'}
    write_json(out/'run.json',manifest);start=time.perf_counter();code=-1
    try:
        with (out/'stdout.log').open('wb') as stdout,(out/'stderr.log').open('wb') as stderr:
            proc=subprocess.run(command,cwd=out,stdout=stdout,stderr=stderr,timeout=a.timeout,check=False);code=proc.returncode
        manifest['returncode']=code;manifest['status']='passed' if code==0 else 'failed'
        if hash_file(input_path)[0]!=r['sha256']:raise ValueError('extractor modified its input copy')
        if hash_file(source)[0]!=r['sha256']:raise ValueError('benchmark changed during run')
        if a.medial:
            medial=inside(out,a.medial)
            if not medial.is_file():raise ValueError('expected medial output missing')
            if a.aflab:
                p=subprocess.run([str(a.aflab.resolve()),'inspect-ma',str(medial)],capture_output=True,text=True,check=True);manifest['medial_metrics']=json.loads(p.stdout)
            if a.render:
                render=[sys.executable,str(Path(__file__).with_name('render.py')),'--reference',str(input_path),'--medial',str(medial),'--out',str(out/'report.png'),'--title',f'{a.algorithm}: {a.specimen}/{a.variant}']
                if a.reconstruction:render+=['--reconstruction',str(inside(out,a.reconstruction))]
                subprocess.run(render,check=True)
        if a.reconstruction:
            q=weld(load(inside(out,a.reconstruction)));ref=weld(load(input_path))
            manifest['reconstruction_stats']=stats(q);manifest['reconstruction_distance_in_input_coordinates']=distance(ref,q,a.seed,a.samples)
    except Exception as exc:manifest['status']='failed';manifest['error']=str(exc);code=1
    finally:
        manifest['elapsed_seconds']=time.perf_counter()-start;manifest['files']=[{'path':p.relative_to(out).as_posix(),'sha256':hash_file(p)[0],'size_bytes':p.stat().st_size} for p in sorted(out.rglob('*')) if p.is_file() and not p.is_symlink() and p!=out/'run.json'];write_json(out/'run.json',manifest)
    print(f'{manifest["status"]}: {out}');return 0 if manifest['status']=='passed' else 1

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--dataset',type=Path,required=True);p.add_argument('--inventory',type=Path,default=ROOT);p.add_argument('--specimen',required=True);p.add_argument('--variant',default='baseline');p.add_argument('--algorithm',required=True);p.add_argument('--version',required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--parameters',default='{}');p.add_argument('--seed',type=int,default=20261201);p.add_argument('--samples',type=int,default=2048);p.add_argument('--timeout',type=float,default=600);p.add_argument('--medial');p.add_argument('--reconstruction');p.add_argument('--aflab',type=Path);p.add_argument('--render',action='store_true');p.add_argument('--allow-failed-input',action='store_true');p.add_argument('command',nargs=argparse.REMAINDER);a=p.parse_args()
    if a.command and a.command[0]=='--':a.command=a.command[1:]
    if not a.command:p.error('extractor command required after --')
    try:return run(a)
    except Exception as exc:print(f'run: {exc}',file=sys.stderr);return 1
if __name__=='__main__':sys.exit(main())
