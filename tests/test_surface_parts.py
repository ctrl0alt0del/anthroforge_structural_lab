import sys
import unittest
from pathlib import Path

import numpy as np
import trimesh

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"experiments/editor"))
from part_edit import edit, picked_data
from surface_parts import parts, pick, proposals, single_boundary


class SurfacePartTests(unittest.TestCase):
    def test_two_separate_caps_do_not_form_a_single_attachment(self):
        sphere = trimesh.creation.icosphere(subdivisions=2)
        z = sphere.triangles_center[:,2]
        self.assertTrue(single_boundary(sphere,z>.65))
        self.assertFalse(single_boundary(sphere,abs(z)>.65))

    def test_round_surface_has_no_protrusion(self):
        self.assertEqual(proposals(trimesh.creation.icosphere(subdivisions=2)),[])

    @unittest.skipUnless((ROOT/"runs/phase2-final/scapula-mattopo-baseline/original.ma").exists(),"Phase 2 fixture required")
    def test_real_acromion_clicks_agree_and_spare_neighboring_landmarks(self):
        from check_acromion import CLICKS, GUARDS
        choices = [pick("scapula",i) for i in CLICKS]
        self.assertEqual(len(set(choices)),1)
        _,selected,faces = parts("scapula")[choices[0]]
        self.assertFalse(selected[list(GUARDS.values())].any())
        self.assertEqual(int(faces.sum()),19102)
        self.assertEqual(picked_data("scapula",CLICKS[0])["count"],int(faces.sum()))

    @unittest.skipUnless((ROOT/"build/Release/aflab_homology.exe").exists() and
                         (ROOT/"runs/phase2-final/scapula-mattopo-baseline/original.ma").exists(),"Native fixtures required")
    def test_real_acromion_removal_preserves_topology(self):
        index = pick("scapula",2725)
        native,mask,stats = edit("scapula",index)
        self.assertEqual(int(native.split(b" ",1)[0]),stats["vertices"])
        self.assertEqual(stats["betti"],[1,0,0])
        self.assertEqual(stats["crossings"],0)
        self.assertTrue(np.any(mask))
        self.assertAlmostEqual(stats["fraction"],.12405,4)
