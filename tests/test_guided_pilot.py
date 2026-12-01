import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import trimesh
from scipy.sparse import csr_matrix

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"experiments/guided"))
from guidance import connected_stroke, shrink_radii
from guarded import acceptable
from run import validate


class GuidedPilotTests(unittest.TestCase):
    def test_normal_clearance_change_shrinks_by_delta_and_stops_at_zero(self):
        old = trimesh.creation.box(extents=[4,4,4])
        new = trimesh.creation.box(extents=[2,4,4])
        centers = np.array([[0,0,0],[.8,0,0],[0,1.9,0]])
        model = (centers,None,None,None,np.array([1.5,.3,.1]))
        np.testing.assert_allclose(shrink_radii(old,new,model)[-1],[.5,0,.1],atol=1e-7)
        np.testing.assert_allclose(shrink_radii(new,old,model)[-1],model[-1])

    def test_stroke_covers_intervening_vertices_and_rejects_disconnected_patches(self):
        network = csr_matrix([[0,1,0,0],[1,0,1,0],[0,1,0,0],[0,0,0,0]])
        self.assertEqual(connected_stroke(network,[0,0,2]),[0,1,2])
        with self.assertRaisesRegex(ValueError,"disconnected"):
            connected_stroke(network,[0,3])

    def test_tunnel_gate_rejects_one_bad_grid(self):
        row = dict(solid_voxel_betti=[1,1,0],reference_voxel_betti=[1,1,0],projected_hole={"reference_opening_covered":.98})
        metric = dict(topology={"betti_z2":[1,1,0]},measurements=[row,row])
        self.assertTrue(acceptable(metric,True))
        metric["measurements"][0] = dict(row,projected_hole={"reference_opening_covered":.94})
        self.assertFalse(acceptable(metric,True))

    def test_rejects_out_of_bounds_or_mismatched_marks(self):
        shape = trimesh.creation.box()
        with TemporaryDirectory() as folder:
            path = Path(folder)/"input.obj"
            path.write_text(shape.export(file_type="obj"))
            for mark in [dict(action="smooth",vertices=[999]),dict(action="smooth",vertices=[0],source_sha256="different")]:
                with self.assertRaises(ValueError):
                    validate("sample",shape,mark,path)


if __name__=="__main__":
    unittest.main()
