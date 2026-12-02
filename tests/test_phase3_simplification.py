"""Regression checks for Phase 3 boundary handling on curves and sheets."""
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"experiments/simplification"))
from acromion import connected, seeded_unions
from boundary_inputs import centre_groups
from lineage import contraction_map, subset_map
from methods import WithinGroup, protect_interfaces, prune
from phase0 import mesh
from phase1_extract import write_ma
from render import load_ma


def line_model():
    xyz = np.array([[0.,0,0],[1,0,0],[2,0,0],[3,0,0]])
    return xyz,np.empty((0,3),int),np.array([[0,1],[1,2],[2,3]]),np.empty(0,int),np.ones(4)


class BoundaryTests(unittest.TestCase):
    def test_chained_contractions_trace_to_the_final_survivor(self):
        origin,destination = contraction_map(4,{"centres":2},np.array([[0,1],[1,2]]))
        np.testing.assert_array_equal(origin,[2,3])
        np.testing.assert_array_equal(destination,[0,0,0,1])

    def test_new_scale_axis_balls_have_no_original_centre(self):
        origin,destination = subset_map(4,np.array([1,3]),2)
        np.testing.assert_array_equal(origin,[-1,-1,1,3])
        np.testing.assert_array_equal(destination,[-1,2,-1,3])

    def test_collapse_keeps_an_interface_at_an_unreachable_budget(self):
        model = line_model()
        group = np.array([0,0,1,1])
        state = WithinGroup(model,group)
        state.reduce(np.arange(4),1)
        self.assertEqual(len(state.live),2)
        self.assertTrue(all(group[a]==group[b] for a,b in state.moves))
        left,right = sorted(state.live)
        self.assertIn(right,state.neighbors[left])

    def test_terminal_cut_cannot_cross_its_attachment_group(self):
        model = line_model()
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            path = folder/"original.ma"
            write_ma(path,model[0],model[-1],model[2],model[1])
            branches = [dict(vertices=[0,1],fraction=.01)]
            for groups, wanted in (([0,0,1,1],3),([0,1,1,1],4)):
                rows = list(prune(folder,np.array(groups),branches,path))
                _,_,result,_ = next(row for row in rows if row[-1])
                self.assertEqual(len(load_ma(result)[0]),wanted)

    def test_scale_axis_keeps_only_cross_group_original_primitives(self):
        xyz,_,_,isolated,r = line_model()
        model = xyz,np.array([[0,1,2]]),np.array([[2,3]]),isolated,r
        cloud = np.array([[1.,2,3,.1]])
        balls,edges,faces = protect_interfaces(model,np.array([0,0,1,1]),cloud)
        self.assertEqual(len(edges),0)
        np.testing.assert_array_equal(balls[faces[0],:3],xyz[:3])
        balls,edges,faces = protect_interfaces(model,np.zeros(4,int),cloud)
        np.testing.assert_array_equal(balls,cloud)
        self.assertFalse(len(edges) or len(faces))

    def test_centre_assignment_votes_by_region_then_patch_and_fills_unowned(self):
        xyz = np.array([[0.,0,0],[3,0,0],[0,2,0],[0,0,2]])
        surface = mesh(xyz,[[0,1,2],[0,1,3],[0,2,3]])
        fields = dict(centre_index=np.zeros(3,int),segments=np.array([0,1,2]),region=np.array([0,0,1]))
        model = (np.stack([xyz[0],surface.triangles_center[2]]),)
        labels,empty = centre_groups(surface,model,fields)
        self.assertEqual(empty,1)
        np.testing.assert_array_equal(labels["regions"],[0,1])
        np.testing.assert_array_equal(labels["patches"],[0,2])

    def test_seeded_union_excludes_disconnected_combinations(self):
        links = np.array([[0,1,0],[1,0,1],[0,1,0]])
        found = {tuple(np.flatnonzero(m)) for m in seeded_unions(0,np.ones(3),links)}
        self.assertEqual(found,{(0,), (0,1), (0,1,2)})
        self.assertFalse(connected(np.array([True,False,True]),links))


if __name__=="__main__":
    unittest.main()
