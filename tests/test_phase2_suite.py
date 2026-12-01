import sys
import unittest
from pathlib import Path
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
from medial_volume import voxelize
from phase2_collapse import Complex
from phase2_scale import maximal_balls
from phase2_scores import closed_simplices, ownership
from phase2_gates import probe_all
from phase2_power_axis import power_cells


def model(points, faces=(), edges=(), radii=None):
    xyz = np.asarray(points,float)
    r = np.ones(len(points)) if radii is None else np.asarray(radii,float)
    return xyz,np.asarray(faces,int).reshape(-1,3),np.asarray(edges,int).reshape(-1,2),np.array([],int),r


class Phase2Tests(unittest.TestCase):
    def test_link_rejects_tetrahedron_shell_and_unfilled_triangle_cycle(self):
        p = [[0,0,0],[1,0,0],[0,1,0],[0,0,1]]
        shell = Complex(model(p,[(0,1,2),(0,1,3),(0,2,3),(1,2,3)]))
        self.assertFalse(shell.link_ok(0,1))
        cycle = Complex(model(p[:3],edges=[(0,1),(1,2),(2,0)]))
        self.assertFalse(cycle.link_ok(1,2))
        disk = Complex(model(p[:3],[(0,1,2)]))
        self.assertTrue(disk.link_ok(0,1))

    def test_sat_unit_scale_reconstructs_mask_including_tunnel(self):
        mask = np.zeros((13,13,9),bool)
        mask[2:11,2:11,2:7] = True
        mask[5:8,5:8,:] = False
        balls = maximal_balls(mask)
        balls[:,3] -= 1e-8
        empty = np.empty((0,3),int)
        result = voxelize(mask.shape,balls,empty,empty[:,:2],np.arange(len(balls)))
        np.testing.assert_array_equal(result,mask)

    def test_ablation_keeps_surviving_edges_and_endpoint_balls(self):
        data = model([[2,2,2],[5,2,2],[2,6,2]],[(0,1,2)],radii=[1,1.2,1])
        balls = np.column_stack((data[0],data[-1]))
        cells = closed_simplices(data)
        shape = (8,8,5)
        slots = ownership(shape,balls,cells)
        xyz = np.indices(shape).reshape(3,-1).T
        q = np.column_stack((xyz,np.zeros(len(xyz))))
        full = probe_all(q,balls,cells)
        for vertex in range(3):
            retained = cells[(cells != vertex).all(axis=1)]
            loss = full & ~probe_all(q,balls,retained)
            np.testing.assert_array_equal(loss.reshape(shape),(slots==vertex).any(axis=3))

    def test_digital_power_owners_match_exhaustive_assignment(self):
        centers = np.array([[2,2,2],[4,2,2],[3,2,2]])
        weights = np.array([9,4,1])
        shape = (8,6,6)
        owners = power_cells(shape,centers,weights,np.arange(3))
        xyz = np.moveaxis(np.indices(shape),0,-1)
        power = weights-((xyz[...,None,:]-centers)**2).sum(axis=-1)
        expected = np.where(power.max(axis=-1)>0,power.argmax(axis=-1),-1)
        np.testing.assert_array_equal(owners,expected)

    def test_empty_sat_and_interior_samples(self):
        self.assertEqual(maximal_balls(np.zeros((5,5,5),bool)).shape,(0,4))
        balls = np.array([[0.,0.,0.,1.],[2.,0.,0.,1.]])
        points = np.array([[1.,.5,0.,0.],[1.,2.,0.,0.]])
        np.testing.assert_array_equal(probe_all(points,balls,np.array([[0,1,1]])),[True,False])


if __name__=="__main__":
    unittest.main()
