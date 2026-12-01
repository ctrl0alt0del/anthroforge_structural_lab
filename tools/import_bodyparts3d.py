#!/usr/bin/env python3
"""Acquire exactly the pinned BodyParts3D mirror blobs; never substitute a mesh."""
import argparse, base64, hashlib, json, struct, tempfile, sys
from pathlib import Path
from urllib.request import Request, urlopen
from inventory import ROOT, register, resolve, entry_path
CATALOG = ROOT / 'bodyparts3d_sources.json'

def git_blob_sha(data):
    return hashlib.sha1(f'blob {len(data)}\0'.encode() + data).hexdigest()

def validate(data, spec):
    if git_blob_sha(data) != spec['git_blob_sha1']:
        raise ValueError('Git blob hash mismatch; upstream changed or invalid download')
    if spec.get('sha256') and hashlib.sha256(data).hexdigest() != spec['sha256']:
        raise ValueError('SHA-256 mismatch')
    if len(data) < 84: raise ValueError('truncated STL')
    n = struct.unpack_from('<I', data, 80)[0]
    if n == 0 or len(data) != 84+50*n: raise ValueError('invalid binary STL')
    if 'triangle_count' in spec and n != spec['triangle_count']: raise ValueError('triangle count mismatch')
    return n

def fetch(url):
    with urlopen(Request(url, headers={'User-Agent':'AnthroForge-Structural-Lab/0.2'}), timeout=45) as response:
        result=response.read(100_000_001)
    if len(result)>100_000_000: raise ValueError('unexpectedly large response')
    return result

def acquire(catalog,spec,directory=None):
    filename=spec['fma']+'.stl';repo=catalog['repository'];path='assets/BodyParts3D_data/stl/'+filename
    raw=f'https://raw.githubusercontent.com/{repo}/{catalog["branch"]}/{path}'
    blob=f'https://api.github.com/repos/{repo}/git/blobs/{spec["git_blob_sha1"]}'
    if directory is not None: data=(directory/filename).read_bytes()
    else:
        try: data=fetch(raw);validate(data,spec)
        except Exception as exc:
            print(f'{spec["id"]}: raw download unavailable or changed ({exc}); trying pinned blob API',file=sys.stderr)
            result=json.loads(fetch(blob))
            if result.get('encoding')!='base64': raise ValueError('unexpected GitHub blob encoding')
            data=base64.b64decode(result['content'])
    n=validate(data,spec)
    provenance={k:catalog[k] for k in ['source','publisher','license','license_url','attribution']}
    provenance.update(name=spec['name'],fma=spec['fma'],git_blob_sha1=spec['git_blob_sha1'],triangle_count=n,source_url=raw,immutable_blob_api=blob,adaptation='STL conversion by mirror; mirror bytes unchanged in inventory')
    return data,filename,provenance

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',type=Path,default=ROOT);p.add_argument('--catalog',type=Path,default=CATALOG);p.add_argument('--from-dir',type=Path,help='offline folder with exact FMA*.stl files');p.add_argument('--id',choices=['rib','femur','scapula','pelvis']);a=p.parse_args()
    catalog=json.loads(a.catalog.read_text());errors=[]
    for spec in catalog['specimens']:
        sid=spec['id']
        if a.id and sid!=a.id:continue
        try:
            if entry_path(a.root,sid).exists():
                validate(resolve(a.root,sid).read_bytes(),spec);print(f'{sid}: already registered and verified');continue
            data,name,provenance=acquire(catalog,spec,a.from_dir)
            with tempfile.TemporaryDirectory() as tmp:
                path=Path(tmp)/name;path.write_bytes(data);rec=register(a.root,sid,sid,path,catalog['units'],provenance)
            print(f'{sid}: registered {rec["size_bytes"]} bytes, sha256={rec["sha256"]}')
        except Exception as exc:errors.append(sid);print(f'{sid}: FAILED: {exc}',file=sys.stderr)
    return 1 if errors else 0
if __name__=='__main__':sys.exit(main())
