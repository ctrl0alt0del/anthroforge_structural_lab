import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"experiments/editor"))
from model import load_ma
from features import attached_region, network, peel, tree_link
from pruning import all_edges, inside, save_subset, subset


def fork():
    xyz = np.array([[0.,0,0],[1,0,0],[2,0,0],[1,1,0],[1,2,0]])
    free = np.array([[0,1],[1,2],[1,3],[3,4]])
    return xyz,np.empty((0,3),int),free,np.empty(0,int),np.ones(5)*.12


class FeatureRemovalTests(unittest.TestCase):
    def test_deleting_selected_branch_excludes_its_tip_and_keeps_both_main_tips(self):
        model = fork()
        region = attached_region(network(model),np.arange(5),[4,3,1],2.)
        self.assertEqual(region,[3,4])
        removed = peel(model,[4,3])
        result = subset(model,removed)
        np.testing.assert_array_equal(inside(result,model[0][[0,2,4]]),[True,True,False])
        np.testing.assert_array_equal(result[0],model[0][:3])
        np.testing.assert_array_equal(result[-1],model[-1][:3])

    def test_simple_deletion_preserves_an_isthmus_and_a_cycle(self):
        self.assertEqual(peel(fork(),[1]),[])
        self.assertFalse(tree_link({1,2,3},{(1,2),(2,3),(1,3)}))
        self.assertTrue(tree_link({1,2,3},{(1,2),(2,3)}))
        self.assertFalse(tree_link({1,2,3,4},{(1,2),(2,3),(1,3)}))

    def test_deleted_triangle_can_leave_a_free_edge(self):
        xyz,_,_,_,r=fork()
        model=(xyz[:3],np.array([[0,1,2]]),np.empty((0,2),int),np.empty(0,int),r[:3])
        small=subset(model,[2])
        self.assertEqual(small[1].shape,(0,3))
        np.testing.assert_array_equal(small[2],[[0,1]])
        self.assertEqual(small[3].size,0)

    def test_export_reuses_original_vertex_records_exactly(self):
        model=fork()
        vertices=[("v "+" ".join(format(v,".17g") for v in (*p,r))).encode() for p,r in zip(model[0],model[-1])]
        source=b"\n".join([b"5 4 0",*vertices,b"e 0 1",b"e 1 2",b"e 1 3",b"e 3 4"])
        part=subset(model,[3,4])
        with TemporaryDirectory() as tmp:
            path=Path(tmp)/"pruned.ma"
            save_subset(path,source,{3,4},part)
            self.assertEqual(path.read_bytes().splitlines()[1:4],vertices[:3])
            np.testing.assert_array_equal(all_edges(load_ma(path)),[[0,1],[1,2]])
