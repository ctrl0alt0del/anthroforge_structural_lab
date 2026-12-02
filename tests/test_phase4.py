import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"experiments/phase4"))
from inputs import ROT, SHIFT, principal, voted
from charts import aligned_error, boundary, disk_parts, parameterize
from curves import spline_stations, transported
from phase0 import mesh
from sheets import edit_sheet, envelope
from trunks import forest_paths


class IntrinsicCoordinatesTests(unittest.TestCase):
    def test_longest_path_omits_short_arm_and_leaves_cycles_to_periodic_solver(self):
        nodes = np.array([[-2.,0,0],[0,0,0],[3,0,0],[0,.15,0]])
        edges = np.array([[0,1],[1,2],[1,3]])
        path, = forest_paths(nodes,edges)
        self.assertEqual(set(path),{0,1,2})
        self.assertEqual(forest_paths(nodes,np.vstack((edges,[2,3]))),[])

    def test_patch_vote_is_area_weighted_and_rejects_ties(self):
        patches = np.zeros(3,int)
        kinds = np.array([0,0,2])
        np.testing.assert_array_equal(voted(kinds,patches,np.array([1.,1.,3.])),[2,2,2])
        with self.assertRaises(ValueError):
            voted(kinds,patches,np.array([1.,1.,2.]))

    def test_periodic_frame_and_arclength_survive_rigid_motion(self):
        u = np.linspace(0,2*np.pi,17)
        p = np.column_stack((np.cos(u),np.sin(u),.15*np.cos(2*u)))
        p[-1] = p[0]
        s,c,t = spline_stations(p,True,.2)
        axes,_ = transported(s,c,t,p,True)
        q,d,n = spline_stations(p@ROT.T+SHIFT,True,.2)
        other,_ = transported(q,d,n,p@ROT.T+SHIFT,True)
        np.testing.assert_allclose(s,q,atol=1e-10)
        np.testing.assert_allclose(axes[0],axes[-1],atol=1e-10)
        np.testing.assert_allclose(other@ROT,axes,atol=1e-10)

    def test_hole_is_cut_without_inventing_faces(self):
        t = np.arange(8)*np.pi/4
        ring = np.column_stack((np.cos(t),np.sin(t),0*t))
        vertices = np.vstack((ring,ring*2))
        i = np.arange(8)
        j = (i+1)%8
        faces = np.vstack((np.column_stack((i,j,j+8)),np.column_stack((i,j+8,i+8))))
        self.assertIsNone(boundary(faces))
        charts = list(disk_parts(vertices,faces,np.arange(len(faces))))
        self.assertGreater(len(charts),1)
        np.testing.assert_array_equal(np.sort(np.concatenate(charts)),np.arange(len(faces)))
        self.assertTrue(all(boundary(faces[part]) is not None for part in charts))

    def test_disk_edit_fixes_boundary_and_retains_thickness(self):
        p = np.array([[0.,0,0],[2,0,0],[2,1,0],[0,1,0],[1,.5,.1]])
        f = np.array([[0,1,4],[1,2,4],[2,3,4],[3,0,4]])
        uv = parameterize(p,f,"uniform")
        q = parameterize(p@ROT.T+SHIFT,f,"uniform")
        self.assertLess(aligned_error(uv,q),1e-10)
        offsets = np.tile([0,0,.08],(5,1))
        moved,delta = edit_sheet(p,f,offsets,uv)
        np.testing.assert_array_equal(moved[:4],p[:4])
        self.assertGreater(np.linalg.norm(delta[4]),np.linalg.norm(offsets[4]))
        v,faces = envelope(moved,f,delta)
        self.assertTrue(mesh(v,faces).is_watertight)

    def test_symmetric_compact_shape_has_no_unique_axis(self):
        p = np.array([[1.,1,1],[1,-1,-1],[-1,1,-1],[-1,-1,1]])
        f = np.array([[0,1,2],[0,3,1],[1,3,2],[0,2,3]])
        c,eig,_ = principal(mesh(p,f),np.arange(4))
        np.testing.assert_allclose(c,0,atol=1e-15)
        np.testing.assert_allclose(eig,eig[0],atol=1e-12)
