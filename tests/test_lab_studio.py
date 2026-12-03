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
from lab_sheet import check_resolution, current, relief_input, restored, sheet_input
from serve import asset_path


class StudioTests(unittest.TestCase):
    def test_relief_transfers_only_radii_on_the_accepted_ridge_control(self):
        from model import specimen
        from part_edit import relief_edit
        from selection_control import Settings
        fixture = specimen("ridge")
        target, _ = relief_edit("ridge",18,Settings("relief",25,.5))
        raw = fixture.model
        labels = np.zeros((len(raw[0]),2),int)
        model, _, _, _, kind = relief_input(fixture.surface,raw,target,labels)
        self.assertEqual(kind,"relief radius transfer")
        np.testing.assert_allclose(model[0],raw[0],atol=1e-14)
        self.assertTrue(np.all(model[-1]<=raw[-1]+1e-13))
        self.assertGreater(np.max(raw[-1]-model[-1]),.01)

    def test_full_resolution_is_the_unchanged_native_with_patch_guidance(self):
        model, content, record = current("pelvis",0)
        raw, native, labels, _, _ = sheet_input("pelvis",None)
        self.assertEqual(content,native)
        self.assertEqual(record["source_sha256"],record["routed_sha256"])
        np.testing.assert_array_equal(model[1],raw[1])
        np.testing.assert_array_equal(record["centre_patches"],labels[:,1])
        self.assertTrue(set(record["centre_dimensions"]).issubset({0,1,2}))

    def test_feature_cut_drives_the_sheet_and_restored_mesh(self):
        feature = criteria("scapula",dict(vertex=2725,mode="guided",scale=25,reach=0))
        self.assertEqual(describe(feature)["patches"],[5,10])
        original = current("scapula",0)[0]
        cut, _, record = current("scapula",0,feature)
        self.assertLess(len(cut[1]),len(original[1]))
        np.testing.assert_array_equal(cut[0],original[0][record["input_routed_vertices"]])
        self.assertLess(restored("scapula",0,feature).volume,restored("scapula",0).volume)

    def test_resolution_steps_include_native_and_reject_invalid_inputs(self):
        for value in (0,.005,.025,.05,.075):
            self.assertEqual(value,check_resolution(value))
        for value in (False,.001,.08,-.005,"0.05",float("nan")):
            with self.assertRaises(ValueError):
                check_resolution(value)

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
