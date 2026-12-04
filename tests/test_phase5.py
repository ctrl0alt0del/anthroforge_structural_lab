"""Protect Phase 5 control geometry and the editor's published fit contract."""
import sys
import unittest
from pathlib import Path
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"experiments/phase5"))
from study5 import study  # Initialise the same geometry modules as the editor.
from lab_primitives import at, catalogue, exported
from parameters import edited
from plates import plate_fit, plate_model
from polygon_plate import polygon_fit
from assessment import intact


class PrimitiveTests(unittest.TestCase):
    def setUp(self):
        xyz=np.array([[0.,0,0],[1,0,0],[1,1,0],[0,1,0],[.5,.5,.15]])
        self.medial=xyz,np.array([[0,1,4],[1,2,4],[2,3,4],[3,0,4]]),np.empty((0,2),int),np.empty(0,int),np.array([0.,.1,.1,.1,.15])

    def test_triangle_control_preserves_zero_radius_and_shared_vertices(self):
        p=plate_fit(self.medial,3,0.)
        actual=plate_model(p)
        np.testing.assert_allclose(actual[0],self.medial[0])
        np.testing.assert_allclose(actual[-1],self.medial[-1])
        self.assertEqual(len(actual[0]),5)
        self.assertEqual(len(p["controls"]),5)

    def test_polygon_handle_controls_a_curved_plate_without_source_mesh(self):
        p=polygon_fit(self.medial,4)
        self.assertEqual(len(p["controls"]),9)
        a,b=plate_model(p),plate_model(edited(p,8,2.,110.,1.))
        np.testing.assert_allclose(a[0][:4],b[0][:4])
        self.assertAlmostEqual(np.linalg.norm(a[0][-1]-b[0][-1]),.02)
        self.assertAlmostEqual(b[-1][-1],1.1*a[-1][-1])

    def test_negative_index_cannot_select_last_candidate(self):
        with self.assertRaises(ValueError):
            at([1,2],-1)

    def test_rim_control_can_move_in_plane_without_changing_its_radius(self):
        p=polygon_fit(self.medial,4)
        q=edited(p,0,2.,100.,1.,"across")
        delta=np.asarray(q["controls"][0])-p["controls"][0]
        self.assertAlmostEqual(delta[-1],0.)
        self.assertAlmostEqual(delta[:3]@p["normal"],0.)
        self.assertAlmostEqual(np.linalg.norm(delta[:3]),.02)

    def test_hip_reports_missing_curve_and_unqualified_sheet(self):
        result=catalogue(dict(case="pelvis",fitInput="benchmark"))
        self.assertIsNone(result["regions"][0]["selected"])
        self.assertIn("No free",result["regions"][1]["candidates"][0]["error"])

    def test_export_uses_edited_values_and_preserves_the_published_fit(self):
        base=dict(case="femur",fitInput="benchmark",regionIndex=1,candidate=0)
        original=exported(base)
        edited_fit=exported(dict(base,edits={"0":[0,110]}))
        self.assertAlmostEqual(edited_fit["primitive"]["axes"][0],original["primitive"]["axes"][0]*1.1)
        self.assertEqual(original,exported(base))
        self.assertTrue(edited_fit["evaluated"]["checks"]["watertight"])

    def test_sheet_topology_is_independent_of_skin_crossings(self):
        checks=dict(crossings=0,watertight=True,winding=True,components=1,euler=0,medial_crossings=0,collapsed_faces=0)
        self.assertFalse(intact(checks,2))
        self.assertFalse(intact(dict(checks,collapsed_faces=1),0))
