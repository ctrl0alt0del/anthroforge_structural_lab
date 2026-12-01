"""Run the CPU BVH checker on an indexed mesh (scale-normalized internally)."""
import json, os, struct, subprocess, tempfile
from pathlib import Path
import numpy as np
PROJECT=Path(__file__).resolve().parents[1]
def intersection_report(m):
    configured=os.getenv('AFLAB_INTERSECTIONS')
    paths=[Path(configured)] if configured else [PROJECT/'build'/p for p in ('aflab_intersections','aflab_intersections.exe','Release/aflab_intersections.exe','Debug/aflab_intersections.exe')]
    exe=next((p.resolve() for p in paths if p.is_file()),None)
    if exe is None:raise RuntimeError('Build aflab_intersections with CMake, or set AFLAB_INTERSECTIONS')
    v=np.asarray(m.vertices,dtype='<f8');v=(v-m.bounds.mean(axis=0))/max(float(np.linalg.norm(m.extents)),1e-30);f=np.asarray(m.faces,dtype='<u4')
    with tempfile.TemporaryDirectory() as tmp:
        p=Path(tmp)/'mesh.bin'
        with p.open('wb') as out:out.write(struct.pack('<II',len(v),len(f)));out.write(np.asarray(v,dtype='<f8').tobytes());out.write(f.tobytes())
        report=json.loads(subprocess.check_output([str(exe),str(p)],text=True))
    report['method']='double_precision_BVH_SAT_incident_inward_trim_1e-6';return report
