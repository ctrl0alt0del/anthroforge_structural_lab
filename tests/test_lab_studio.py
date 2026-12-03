"""Regression checks for specimen handoff, archive settings and exported edit coordinates."""
import sys
import unittest
from pathlib import Path
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"experiments/editor"))
from lab_data import outward, triangles
from lab_feature import criteria, describe
from lab_service import studio_api
from lab_validation import check_displayed, pieces
from serve import asset_path


class StudioTests(unittest.TestCase):
    def test_inward_reconstructed_skin_exports_outward_without_modifying_its_input(self):
        from trimesh.creation import box
        raw = box()
        raw.invert()
        self.assertGreater(outward(raw).volume,0)
        self.assertLess(raw.volume,0)

    def test_point_uses_the_same_two_native_patches_as_the_phase3_study(self):
        chosen = criteria("scapula",dict(vertex=2725,mode="neck",scale=25,reach=0))
        result = describe(chosen)
        self.assertEqual(result["patches"],[5,10])
        self.assertAlmostEqual(result["share"],.12442569779978348)

    def test_archived_method_setting_cannot_silently_change(self):
        with self.assertRaises(ValueError):
            studio_api("/api/lab/model",dict(case="rib",arm="patches",method="E07",setting="0.93"))

    def test_legacy_examples_and_new_entry_resolve_independently(self):
        self.assertEqual(asset_path("/").parent.name,"studio")
        self.assertEqual(asset_path("/?example=acromion").name,"pick.html")
        self.assertEqual(asset_path("/feature-editor").name,"pick.html")
        self.assertIsNone(asset_path("/studio/../../README.md"))

    def test_edited_mesh_check_measures_the_export_precision(self):
        xyz = np.array([[-1.,0,0],[1,0,0],[0,1,0],[0,.4,2],[0,.4,3],[0,.9,3]])
        edited = xyz.copy()
        edited[3,2] = -1
        shape = triangles(xyz,[[0,1,2],[3,4,5]])
        compact = dict(kind="compact",geometry=shape,edited=triangles(edited,[])["points"])
        self.assertEqual(check_displayed(compact,{"size":100})["crossings"],0)
        self.assertEqual(check_displayed(compact,{"size":110})["crossings"],1)

    def test_single_station_moves_only_its_own_profile(self):
        xyz = np.zeros((64,3))
        xyz[:,0] = np.tile(np.linspace(-1,1,32),2)
        shape = triangles(xyz,[[0,1,32]])
        path = dict(order=[1,3],loft=dict(shape,edited=shape["points"]),centres=[[0,0,0]]*4,
                    axes=[[[1,0,0],[0,1,0]]]*4)
        edits = {"0/3":dict(width=100,height=100,offset=50)}
        output = pieces(dict(kind="curve",paths=[path]),dict(size=100,stations=edits))[0][0]
        np.testing.assert_allclose(output[:32],xyz[:32],atol=1e-7)
        np.testing.assert_allclose(output[32:,0],xyz[32:,0]+1,atol=1e-7)
