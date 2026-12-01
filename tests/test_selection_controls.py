import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"experiments/editor"))
from model import load, specimen
from part_edit import part_operation, relief_edit
from relief import raised_patch
from selection_control import Settings, resolve, settings


class ParameterTests(unittest.TestCase):
    def test_invalid_boundary_or_radius_is_rejected(self):
        for values in ({"reach":.2},{"reach":17},{"reach":float("nan")},{"scale":True},{"scale":0},{"mode":"unknown"}):
            with self.subTest(values=values), self.assertRaises(ValueError):
                settings(values)


@unittest.skipUnless((ROOT/"runs/phase2-final/plate_control-mattopo-ridge/original.ma").exists(),"Phase 2 control inputs required")
class ControlMeshTests(unittest.TestCase):
    def test_extent_reaches_entire_measured_ridge_from_either_end(self):
        case = specimen("ridge")
        options = Settings("relief",25,.5)
        patch = resolve("ridge",18,options)
        self.assertTrue(np.array_equal(patch.faces,resolve("ridge",1679,options).faces))
        tight = resolve("ridge",18,Settings("relief",25,0))
        self.assertTrue(np.all(patch.faces[tight.faces]))
        smooth = load(case.path.with_name("smooth.obj"))
        lift = np.linalg.norm(case.surface.vertices-smooth.vertices,axis=1)
        self.assertTrue(patch.vertices[lift>.12*lift.max()].all())
        target,_ = relief_edit("ridge",18,options)
        np.testing.assert_array_equal(target.vertices[~patch.vertices],case.surface.vertices[~patch.vertices])
        self.assertLess(target.volume,case.surface.volume)

    def test_relief_rejects_same_click_on_smooth_control_and_opposing_faces_at_plate_rim(self):
        case = specimen("ridge")
        smooth = load(case.path.with_name("smooth.obj"))
        with self.assertRaisesRegex(ValueError,"no distinct rise"):
            raised_patch(smooth,18,25)
        rim = int(np.argmax(case.surface.vertices[:,1]))
        with self.assertRaisesRegex(ValueError,"wraps around"):
            raised_patch(case.surface,rim,25)

    def test_ridge_surface_cannot_be_exported_as_native_medial_data(self):
        data = dict(vertex=18,format="ma",settings=dict(mode="relief",scale=25,reach=.5))
        with self.assertRaisesRegex(ValueError,"OBJ"):
            part_operation("/api/part-export","ridge",data)

    def test_wider_acromion_boundary_includes_previously_unpickable_point(self):
        neutral = Settings("part",25,0)
        wider = Settings("part",25,8)
        with self.assertRaises(ValueError):
            resolve("scapula",19065,neutral)
        small = resolve("scapula",2725,neutral)
        large = resolve("scapula",19065,wider)
        self.assertTrue(large.faces[small.faces].all())
        self.assertGreater(large.faces.sum(),small.faces.sum())
        np.testing.assert_array_equal(large.faces,resolve("scapula",2725,wider).faces)
        self.assertFalse(large.vertices[[22009,46811,43496]].any())

    def test_small_detail_can_be_selected_when_removal_fails(self):
        options = Settings("relief",6,0)
        case = specimen("femur_bump")
        patch = resolve("femur_bump",661,options)
        self.assertLess(case.surface.area_faces[patch.faces].sum()/case.surface.area,.005)
        with self.assertRaisesRegex(ValueError,"cap would fold or open"):
            relief_edit("femur_bump",661,options)
