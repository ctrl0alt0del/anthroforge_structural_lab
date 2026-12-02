import base64
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
from scipy.sparse import csr_matrix

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments/phase3"))
from classification import connectivity, face_colors, labels, multiscale, named_segments, neighborhood, regularize
from experiments.phase3.run import read_segments
from region_views import visible_regions


class DimensionalEvidenceTests(unittest.TestCase):
    def test_region_hit_map_preserves_background_occlusion_and_component_ids(self):
        lookup = np.array([[-1, 1, 0, 2], [2, -1, 1, 0]])
        projected = visible_regions(lookup, np.array([0, 2, 0, 1]))
        pairs = np.frombuffer(base64.b64decode(projected["runs"]), "<u4").reshape(-1,2)
        counts = np.diff(np.r_[0, pairs[:,0]])
        pixels = np.repeat(pairs[:,1], counts).reshape(lookup.shape)
        np.testing.assert_array_equal(pixels, [[0,3,1,1],[1,0,3,1]])
        self.assertEqual(set(projected["anchors"]), {0,2})
        for region, (x,y) in projected["anchors"].items():
            self.assertEqual(pixels[y,x], region + 1)

    def test_compact_curve_and_plate_scores_are_rigid_invariant(self):
        grid = np.array(np.meshgrid(*([np.arange(-2, 3)] * 3))).reshape(3,-1).T
        a = .72
        rot = np.array([[np.cos(a),-np.sin(a),0],[np.sin(a),np.cos(a),0],[0,0,1]])
        for expected, spans in enumerate(([1,1,1],[1,.1,.1],[1,1,.1])):
            values = (grid * spans) @ rot + [3,-5,1]
            self.assertEqual(np.argmax(neighborhood(values, 2*min(spans))[0]), expected)

    def test_connectivity_mixed_incidence(self):
        model = (np.zeros((5,3)),np.array([[0,1,2]]),np.array([[2,3]]),[4],np.ones(5))
        np.testing.assert_array_equal(labels(connectivity(model)),[2,2,2,1,0])

    def test_missing_scales_stay_unresolved(self):
        levels = np.full((2,3,3),np.nan)
        levels[1,1:] = [[.25,.25,.5],[.02,.95,.03]]
        scores, chosen = multiscale(levels)
        np.testing.assert_array_equal(labels(scores),[-1,1])
        np.testing.assert_array_equal(chosen,[-1,2])

    def test_adjacent_components_and_missing_segment_evidence(self):
        scores = np.array([[1.,0,0],[0,1,0],[np.nan]*3])
        rows = named_segments(scores, np.array([2,2,0]), np.array([3.,1.,2.]))
        np.testing.assert_allclose(rows[0], [.75,.25,0])
        self.assertTrue(np.isnan(rows[2]).all())
        graph = csr_matrix(np.array([[0,1,0],[1,0,0],[0,0,0]]))
        groups = [(i,graph[i]) for i in face_colors(graph)]
        result, info = regularize(np.array([[1,0,0],[.49,.51,0],[0,.45,.55]]),groups)
        np.testing.assert_array_equal(result,[0,0,2])
        self.assertTrue(info["converged"])

    def test_cgal_faces_are_matched_by_vertices(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)/"sdf.txt"
            p.write_text("3 0 2 .8 1\n1 2 0 .3 0\n")
            faces = np.array([[0,1,2],[0,2,3]])
            sdf, region = read_segments(p,faces)
            np.testing.assert_allclose(sdf,[.3,.8])
            np.testing.assert_array_equal(region,[0,1])
            with self.assertRaises(ValueError):
                read_segments(p,faces[[0,0]])


if __name__ == "__main__":
    unittest.main()
