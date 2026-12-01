"""Analytic checks for the Phase 1 reconstruction and localization diagnostics."""
import sys
import unittest
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from medial_volume import voxelize
from phase1_fidelity import opening, thickness_errors, voxel_betti, grid


def solid(balls, triangles=(), edges=(), isolated=()):
    return voxelize((19,19,19), np.asarray(balls,float),
                    np.asarray(triangles,int).reshape(-1,3), np.asarray(edges,int).reshape(-1,2),
                    np.asarray(isolated,int))


class ReconstructionTests(unittest.TestCase):
    def test_grid_stays_anchored_when_candidate_extends_outside(self):
        from types import SimpleNamespace
        surface = SimpleNamespace(extents=np.ones(3), bounds=np.array([[0,0,0],[1,1,1]]))
        a, pitch, _ = grid(surface, np.array([[.5,.5,.5,.2]]), 100)
        b, _, _ = grid(surface, np.array([[.1,.4,.5,.71]]), 100)
        np.testing.assert_allclose((a-b)/pitch, np.rint((a-b)/pitch))

    def test_solid_tunnel_and_void(self):
        mask = np.ones((9, 9, 9), bool)
        mask[:, 2, 2] = False
        mask[5, 5, 5] = False
        self.assertEqual(voxel_betti(mask), [1, 1, 1])

    def test_ball(self):
        mask = solid([[9,9,9,3]], isolated=[0])
        coords = np.indices(mask.shape)
        self.assertTrue(np.array_equal(mask, ((coords-9)**2).sum(axis=0) <= 9))

    def test_cone_with_changing_radius(self):
        mask = solid([[3,9,9,1],[15,9,9,4]], edges=[[0,1]])
        self.assertTrue(mask[9,11,9])
        self.assertFalse(mask[9,12,9])
        self.assertTrue(mask[15,13,9])

    def test_slab_interior_and_edge(self):
        mask = solid([[2,2,8,2],[15,2,8,2],[2,15,8,2]], triangles=[[0,1,2]])
        self.assertTrue(mask[6,6,10])
        self.assertFalse(mask[6,6,11])
        self.assertTrue(mask[9,9,8])
        self.assertFalse(mask[14,14,8])

    def test_missed_tunnel_and_chords(self):
        block = np.zeros((9,9,9),bool)
        block[1:8,1:8,1:8] = True
        ring = block.copy()
        ring[:,3:6,3:6] = False
        self.assertEqual(opening(ring,block)["reference_opening_covered"],0)
        self.assertEqual(opening(ring,ring)["reference_opening_covered"],1)
        self.assertTrue((thickness_errors(ring,np.zeros_like(ring),0) == 1).all())


if __name__ == "__main__":
    unittest.main()
