import sys
import unittest
from copy import deepcopy
from pathlib import Path
import numpy as np
import trimesh

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"tools"))
from cgal_loft.guide import chains
from cgal_loft.loft import build_group, match, segments, world
from cgal_loft.sections import cutter, profile
from phase0 import to_vtk
from replay_cgal_loft import edit_ring


class LoftTests(unittest.TestCase):
    def test_cycle_and_branch_cover_edges_once(self):
        edges = [(0, 1), (1, 2), (2, 0), (2, 3), (4, 5), (5, 6), (6, 4)]
        paths, leaves = chains(edges)
        visited = [tuple(sorted(edge)) for path in paths for edge in zip(path, path[1:])]
        self.assertCountEqual(visited, [tuple(sorted(edge)) for edge in edges])
        self.assertEqual(sum(p[0] == p[-1] for p in paths), 2)
        self.assertEqual(leaves, {3})

    def test_measured_cylinder_replays_and_edits_one_section(self):
        source = trimesh.creation.cylinder(radius=1, height=2, sections=32)
        cut = cutter(to_vtk(source))
        sections = [profile(cut, np.array([0., 0., z]), np.array([0., 0., 1.]), 128) for z in (-.8, 0., .8)]
        model = dict(branches=[dict(groups=[match(sections, False)])])
        group = model["branches"][0]["groups"][0]
        initial = build_group(group)
        edited = deepcopy(model)
        self.assertEqual(edit_ring(edited, 1.25), (0, 1))
        result = build_group(edited["branches"][0]["groups"][0])
        self.assertTrue(initial.is_watertight and result.is_winding_consistent)
        self.assertAlmostEqual(initial.volume, source.volume*.8, delta=.02)
        self.assertGreater(result.volume, initial.volume)
        np.testing.assert_allclose(initial.vertices[:128], result.vertices[:128])
        np.testing.assert_allclose(initial.vertices[-128:], result.vertices[-128:])

    def test_missing_cut_splits_path_and_opens_cycle(self):
        section = dict(center=[0, 0, 0], axes=[[1, 0, 0], [0, 1, 0]], uv=[[0, 0], [1, 0], [0, 1]])
        profiles = [deepcopy(section) for _ in range(5)]
        profiles[2] = None
        self.assertEqual([len(g["sections"]) for g in segments(deepcopy(profiles), False)], [2, 2])
        closed = segments(profiles, True)
        self.assertEqual(len(closed[0]["sections"]), 4)
        self.assertFalse(closed[0]["closed"])

    def test_archive_closed_ring_and_seam(self):
        from replay_cgal_loft import read_model
        model = read_model(ROOT/"benchmarks/cgal-loft/ring/profiles.zip", "24x32")
        group = model["branches"][0]["groups"][0]
        ring = build_group(group)
        self.assertTrue(group["closed"] and ring.is_watertight and ring.is_winding_consistent)
        self.assertEqual(ring.euler_number, 0)
        self.assertEqual(len(ring.vertices), len(group["sections"])*len(world(group["sections"][0])))


if __name__ == "__main__":
    unittest.main()
