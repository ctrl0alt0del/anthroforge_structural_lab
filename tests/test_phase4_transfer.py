"""Check the source correspondence used for downstream Phase 4 comparisons."""
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"experiments/phase4_transfer"))
from guide_transfer import label_votes, owners
from phase0 import mesh
from sheet_transfer import transferred
from native_charts import direct_charts


class TransferTests(unittest.TestCase):
    def test_uniform_coordinates_do_not_imply_a_movable_chart(self):
        points = np.eye(3)
        rows = direct_charts("single", (points, np.array([[0, 1, 2]])))
        uniform = next(r for r in rows if r["method"] == "uniform")
        self.assertTrue(uniform["valid_uv"])
        self.assertEqual(uniform["interior_vertices"], 0)
        self.assertFalse(uniform["two_sided_bend"])

    def test_direct_bend_moves_a_flat_disk_with_mixed_face_winding(self):
        points = np.array([[0,0,0], [1,0,0], [1,1,0], [0,1,0], [.5,.5,0.]])
        faces = np.array([[0,1,4], [4,2,1], [2,3,4], [4,0,3]])
        rows = direct_charts("disk", (points, faces))
        uniform = next(r for r in rows if r["method"] == "uniform")
        self.assertEqual(uniform["interior_vertices"], 1)
        self.assertTrue(uniform["two_sided_bend"])

    def setUp(self):
        self.surface = mesh([[0,0,0],[1,0,0],[0,1,0],[0,0,2]],[[0,1,2],[0,3,1]])
        self.ids = np.array([0,1])

    def test_removed_vertices_do_not_vote_for_a_surviving_centre(self):
        dest = np.array([0,-1,-1,1])
        votes = label_votes(self.surface,self.ids,dest,3)
        np.testing.assert_allclose(votes, [[1/6,1/3],[0,1/3],[0,0]])

    def test_single_nonzero_region_id_is_preserved(self):
        graph = (self.surface.vertices,np.array([[0,1]]),np.arange(4))
        np.testing.assert_array_equal(owners(self.surface,np.array([7,7]),graph),[7]*4)

    def test_reconstructed_surface_samples_source_triangles_in_world_coordinates(self):
        faces = self.surface.faces[[1,0]]
        reconstructed = mesh(self.surface.vertices,faces)
        np.testing.assert_array_equal(transferred(reconstructed,self.surface,self.ids),[1,0])


if __name__=="__main__":
    unittest.main()
