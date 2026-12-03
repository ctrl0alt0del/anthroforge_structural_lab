"""Regress the Phase 3.1 seam adapter, acceptance screen and archived research matrix."""
import hashlib
import json
import sys
import unittest
from pathlib import Path
from zipfile import ZipFile
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"experiments/sheet_simplification"))
from common import BONES, COMPARISONS, LEVELS, incidence
from contractions import Gueziec, regular_star
from sheet_evaluate import failures
from patches import local_patch
from phase2_collapse import Complex


class SheetComparisonTests(unittest.TestCase):
    def test_two_disjoint_fans_touching_at_a_vertex_are_not_a_regular_star(self):
        v = np.eye(7,3)
        f = np.array([[0,1,2],[0,2,3],[0,3,1],[0,4,5],[0,5,6],[0,6,4]])
        state = Complex((v,f,[],[],np.ones(7)))
        self.assertFalse(regular_star(state,0,{}))

    def test_global_junction_stays_cut_when_only_two_faces_are_visible_locally(self):
        xyz = np.array([[0.,0,0],[1,0,0],[1,1,0],[0,1,0]])
        f = np.array([[0,1,2],[0,2,3]])
        origin, local = local_patch(xyz,f,{(0,2)})
        self.assertEqual(len(origin),6)
        self.assertTrue(np.all(incidence(local)[2]==1))
        np.testing.assert_array_equal(np.sort(origin[local],axis=1),np.sort(f,axis=1))

    def test_scalar_change_limits_a_short_collapse(self):
        v = np.array([[0.,0,0],[.0001,0,0],[0,.1,0]])
        model = v,np.array([[0,1,2]]),[],[],np.array([0.,.08,.08])
        rule = Gueziec(model,.01,set())
        self.assertAlmostEqual(rule.cost(0,1),.08)
        self.assertGreater(rule.cost(0,1),rule.tol)

    def test_every_requested_output_reopens_with_its_measured_face_count(self):
        folder = ROOT/"benchmarks/phase3-1"
        records = json.loads((folder/"manifest.json").read_text())["rows"]
        with ZipFile(folder/"geometry.zip") as archive:
            for row in records:
                data = archive.read(row["member"])
                self.assertEqual(hashlib.sha256(data).hexdigest(),row["sha256"])
                self.assertEqual(int(data.splitlines()[0].split()[2]),row["triangles"])
        actual = {(r["specimen"],r["method"],r["level"]) for r in records if r["level"]}
        self.assertEqual(actual,{(b,m,t) for b in BONES for m in COMPARISONS for t in LEVELS})
        for row in records:
            if row["level"]:
                base = next(r for r in records if r["method"]=="Original" and r["specimen"]==row["specimen"])
                self.assertEqual(row["failures"],failures(row,row["level"],base))
