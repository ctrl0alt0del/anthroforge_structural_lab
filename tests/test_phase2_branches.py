import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"tools"))
from phase1_extract import write_ma
from phase2_branches import removals, terminal_branches, write_reduced
from render import load_ma


class BranchLengthTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.source = Path(temp.name)/"original.ma"
        self.target = Path(temp.name)/"result.ma"

    def fixture(self, points, edges, faces=()):
        write_ma(self.source, points, np.arange(len(points))+.5, edges, faces)

    def test_sheet_anchor_splits_free_chain_and_preserves_face_and_radii(self):
        self.fixture([(0,0,0),(1,0,0),(0,1,0),(0,0,.1),(0,0,-1)],
                     [(3,0),(0,4)], [(0,1,2)])
        paths = terminal_branches(self.source, 1)
        self.assertCountEqual([p["vertices"] for p in paths], [[3,0],[4,0]])
        removed, count = removals(paths, .1)
        self.assertEqual((removed, count), ([3],1))
        write_reduced(self.source, self.target, removed)
        _, faces, free, _, radii = load_ma(self.target)
        np.testing.assert_array_equal(faces, [[0,1,2]])
        np.testing.assert_array_equal(free, [[0,3]])
        np.testing.assert_array_equal(radii, [.5,1.5,2.5,4.5])

    def test_single_path_cycle_and_isolated_point_are_retained(self):
        self.fixture([(i,0,0) for i in range(7)], [(0,1),(1,2),(3,4),(4,5),(5,3)])
        self.assertEqual(terminal_branches(self.source, 1), [])

    def test_curved_branch_uses_arclength_and_keeps_shared_junction(self):
        self.fixture([(0,0,0),(1,0,0),(1,1,0),(0,2,0),(0,0,2)],
                     [(0,1),(1,2),(0,3),(0,4)])
        paths = terminal_branches(self.source, 2)
        self.assertEqual(removals(paths, .9), ([],0))
        self.assertEqual(removals(paths, 1), ([1,2,3,4],3))
        self.assertEqual(removals(paths, 0), ([],0))


if __name__ == "__main__":
    unittest.main()
