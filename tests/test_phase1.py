#!/usr/bin/env python3
"""Phase 1 algorithm contracts and exact combinatorial homology tests."""
import json,subprocess,sys,tempfile,unittest
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
from phase1_extract import stiffness,area_mass,write_ma,cmcf,voronoi
from phase0 import load
from render import load_ma
import os
BUILD=Path(os.environ.get('AFLAB_BUILD_DIR',str(ROOT/'build')))
def exe(n):
 for p in [BUILD/n,BUILD/(n+'.exe'),BUILD/'Release'/(n+'.exe')]:
  if p.is_file():return p.resolve()
 raise RuntimeError(f'{n} not built; build with CMake first')
class Phase1Tests(unittest.TestCase):
 def test_stiffness(self):
  v=np.array([[0.,0,0],[1.,0,0],[0,1.,0],[0,0,1.]])
  f=np.array([[0,2,1],[0,1,3],[1,2,3],[2,0,3]])
  s=stiffness(v,f).toarray();self.assertTrue(np.allclose(s,s.T));self.assertTrue(np.allclose(s@np.ones(4),0));self.assertGreaterEqual(np.linalg.eigvalsh(s).min(),-1e-12);area,mass=area_mass(v,f);self.assertAlmostEqual(area.sum(),mass.sum())
 def homology(self,v,e,f):
  with tempfile.TemporaryDirectory() as td:
   p=Path(td)/'test.ma';write_ma(p,np.asarray(v,float),np.ones(len(v)),e,f);r=subprocess.run([str(exe('aflab_homology')),str(p)],capture_output=True,text=True,check=True);return json.loads(r.stdout)['betti_z2']
 def test_homology_tree(self):self.assertEqual(self.homology([[0,0,0],[1,0,0],[0,1,0],[0,0,1]],[[0,1],[0,2],[0,3]],[]),[1,0,0])
 def test_homology_loop_and_isolated(self):self.assertEqual(self.homology([[0,0,0],[1,0,0],[0,1,0],[0,0,1]],[[0,1],[1,2],[2,0]],[]),[2,1,0])
 def test_homology_disk(self):self.assertEqual(self.homology([[0,0,0],[1,0,0],[0,1,0]],[],[[0,1,2]]),[1,0,0])
 def test_homology_closed_surface(self):self.assertEqual(self.homology([[0,0,0],[1,0,0],[0,1,0],[0,0,1]],[],[[0,1,2],[0,1,3],[0,2,3],[1,2,3]]),[1,0,1])
 def test_cmcf_ring_correspondence(self):
  m=load(ROOT/'benchmarks/phase0-v2/meshes/ring/baseline.obj')
  with tempfile.TemporaryDirectory() as td:
   p=Path(td);r=cmcf(m,p,exe('aflab_contract_graph'));v,f,e,_,rad=load_ma(p/'result.ma');assignment=np.load(p/'surface_to_graph.npy');self.assertEqual(len(assignment),len(m.vertices));self.assertTrue((assignment>=0).all() and (assignment<len(v)).all());self.assertEqual(r['graph_cycle_rank'],1);self.assertEqual(r['components'],1);self.assertEqual(len(f),0);self.assertTrue((rad>=0).all())
 def test_voronoi_remeshed_plate(self):
  m=load(ROOT/'benchmarks/phase0-v2/meshes/bent_plate/isotropic_remesh.obj')
  with tempfile.TemporaryDirectory() as td:
   p=Path(td);r=voronoi(m,p);v,f,e,_,rad=load_ma(p/'result.ma');assignment=np.load(p/'surface_to_pole.npy');self.assertEqual(len(assignment),len(m.vertices));self.assertTrue((assignment>=-1).all() and (assignment<len(v)).all());self.assertGreater(len(f),0);self.assertEqual(r['components'],1);self.assertGreater(r['pole_correspondence_coverage'],.99);self.assertTrue((rad>0).all())
if __name__=='__main__':unittest.main()
