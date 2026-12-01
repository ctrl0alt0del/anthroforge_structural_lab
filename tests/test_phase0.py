#!/usr/bin/env python3
import hashlib,json,sys,tempfile,unittest
from pathlib import Path
import numpy as np
import trimesh
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from inventory import inventory_status,resolve
from import_bodyparts3d import git_blob_sha,validate,acquire
from phase0 import mesh,weld,stats,normalize,transform,variants,distance,to_vtk,from_vtk
from intersections import intersection_report
from isotropic import isotropic

class ImportTests(unittest.TestCase):
    def test_pin_validation_and_offline(self):
        data=trimesh.creation.icosphere(subdivisions=1).export(file_type='stl')
        spec={'id':'rib','name':'synthetic unit test only','fma':'FMA_TEST','git_blob_sha1':git_blob_sha(data),'sha256':hashlib.sha256(data).hexdigest(),'triangle_count':80}
        self.assertEqual(validate(data,spec),80)
        with self.assertRaises(ValueError):validate(data[:-1]+bytes([data[-1]^1]),spec)
        with self.assertRaises(ValueError):validate(b'<html>not an STL</html>',spec)
        with tempfile.TemporaryDirectory() as t:
            folder=Path(t);(folder/'FMA_TEST.stl').write_bytes(data)
            catalog={'repository':'owner/repo','branch':'main',**{k:'test' for k in ['source','publisher','license','license_url','attribution']}}
            self.assertEqual(acquire(catalog,spec,folder)[0],data)

class GeometryTests(unittest.TestCase):
    def test_topology(self):
        sphere=trimesh.creation.icosphere(subdivisions=1);ring=trimesh.creation.torus(major_radius=1,minor_radius=.25,major_sections=20,minor_sections=12)
        self.assertEqual(stats(sphere)['surface_betti'],[1,0,1]);self.assertEqual(stats(ring)['surface_betti'],[1,2,1]);self.assertEqual(stats(mesh(sphere.vertices,sphere.faces[1:]))['boundary_edges'],3)
    def test_weld(self):
        q=trimesh.creation.icosphere(subdivisions=1);soup=mesh(q.vertices[q.faces].reshape(-1,3),np.arange(3*len(q.faces)).reshape(-1,3));self.assertEqual(stats(weld(soup))['surface_betti'],[1,0,1])
    def test_transform_distance(self):
        q,T,_=normalize(trimesh.creation.icosphere(subdivisions=1));self.assertLess(distance(q,transform(transform(q,T),np.linalg.inv(T)),10,64)['sampled_hausdorff'],1e-12)
    def test_deterministic_perturbations(self):
        q,_,_=normalize(trimesh.creation.icosphere(subdivisions=1))
        a={name:make().vertices.copy() for name,make,*_ in variants(q,42) if 'noise' in name or 'bump' in name};b={name:make().vertices.copy() for name,make,*_ in variants(q,42) if 'noise' in name or 'bump' in name}
        self.assertEqual(set(a),set(b));self.assertTrue(all(np.array_equal(a[k],b[k]) for k in a))
class IntersectionTests(unittest.TestCase):
    def test_crossing_nonincident(self):
        q=mesh([[-1,-1,0],[1,-1,0],[0,1,0],[0,-.5,-1],[0,-.5,1],[0,.7,0]],[[0,1,2],[3,4,5]])
        self.assertEqual(intersection_report(q)['pair_count'],1)
    def test_coplanar_and_separated(self):
        q=mesh([[0,0,0],[2,0,0],[0,2,0],[.2,.2,0],[.6,.2,0],[.2,.6,0]],[[0,1,2],[3,4,5]])
        self.assertEqual(intersection_report(q)['pair_count'],1)
        q.vertices[3:,2]=.01;self.assertEqual(intersection_report(q)['pair_count'],0)
    def test_adjacent_valid_and_overlap(self):
        q=mesh([[0,0,0],[1,0,0],[0,1,0],[1,1,0]],[[0,1,2],[1,3,2]])
        self.assertEqual(intersection_report(q)['pair_count'],0)
        q.vertices[3]=[.2,.2,0];self.assertEqual(intersection_report(q)['pair_count'],1)
    def test_shared_vertex_crossing(self):
        q=mesh([[0,0,0],[2,0,0],[0,2,0],[.8,.8,-1],[.8,.8,1]],[[0,1,2],[0,3,4]])
        self.assertEqual(intersection_report(q)['pair_count'],1)
    def test_closed_clean(self):
        q=trimesh.creation.icosphere(subdivisions=2);self.assertEqual(intersection_report(q)['pair_count'],0)
class RemeshTests(unittest.TestCase):
    def test_ring_remesh(self):
        q,_,_=normalize(trimesh.creation.torus(major_radius=1,minor_radius=.25,major_sections=24,minor_sections=12));r,report=isotropic(q,to_vtk,from_vtk,mesh,iterations=2,max_faces=2000,min_faces=1200)
        self.assertEqual(stats(r)['surface_betti'],[1,2,1]);self.assertEqual(intersection_report(r)['pair_count'],0);self.assertTrue(any(x['accepted'] for x in report['iterations']))
if __name__=='__main__':unittest.main()
