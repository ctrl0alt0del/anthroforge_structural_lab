"""Exercise opposite contour excursions, anchored branches and replayed medial sheets."""
import json
import sys
import unittest
from pathlib import Path
from zipfile import Path as Member, ZipFile
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"experiments/sheet_simplification"))
from bump_paths import candidates, incident_sides
from bump_run import fixed_height, rounded_input
from detail_run import STORE
from common import load_ma, checked_ma
from bump_fit import displacement
from test_corner_fit import check_binding


def strip(height):
    x = np.array([-.04,-.02,0,.02,.04,.06,.08])
    y = np.array([0,0,0,height,0,0,0])
    rim = np.column_stack((x,y,np.zeros_like(x)))
    other = rim.copy()
    other[:,1] = .05
    faces = [[i,i+1,i+7] for i in range(6)] + [[i+1,i+8,i+7] for i in range(6)]
    return np.vstack((rim,other)),np.asarray(faces)


def strip_events(height):
    points,faces = strip(height)
    return list(candidates(points,"rim",np.arange(7),incident_sides(faces),set(range(7))))


class ExcursionTests(unittest.TestCase):
    def test_inward_and_outward_have_the_same_height(self):
        for amplitude,side in [(.012,"inward"),(-.012,"outward")]:
            events = strip_events(amplitude)
            measured = next(e for e in events if e["path"] == [2,3,4])
            self.assertEqual(measured["side"],side)
            self.assertAlmostEqual(measured["height"],abs(amplitude))

    def test_straight_or_shallow_rim_has_no_detected_bump(self):
        for amplitude in (0,.001):
            self.assertFalse(strip_events(amplitude))

    def test_one_span_can_cross_the_trend_in_both_directions(self):
        points, _ = strip(0.)
        points[2,1],points[4,1] = -.008,.007
        ids = np.arange(1,6)
        ends = np.repeat(np.arange(len(points))[:,None],2,axis=1)
        fields = ends,np.zeros(len(points))
        delta = displacement(points,ids,fields,set(ids),True)
        np.testing.assert_allclose((points+delta)[ids,1],0,atol=1e-14)
        self.assertTrue(delta[2,1]>0 and delta[4,1]<0)

    def test_monotone_right_angle_does_not_return_to_the_trend(self):
        from bump_paths import excursion
        from detail_curves import arclength
        points = np.array([[-.04,0,0],[-.02,0,0],[0,0,0],[0,.02,0],[0,.04,0]])
        self.assertIsNone(excursion(points,arclength(points),1,3))


def check_events(test, item, source, output, rounded, diagonal):
    for e in item["events"]:
        ids = e["path"]
        shoulders = source[0][[ids[0],ids[-1]]]
        for points,path,key in [(source[0],ids,"height"),(output[0],ids,"after"),(rounded,e["rounded_path"],"rounded")]:
            test.assertAlmostEqual(fixed_height(points,path,shoulders,diagonal),e[key],places=11)
        test.assertLessEqual(e["after"],e["height"]+1e-12)
        np.testing.assert_allclose(output[0][[ids[0],ids[-1]]],shoulders,atol=2e-14,rtol=0)
        if e["limit"] == "shared attachment":
            np.testing.assert_allclose(output[0][ids],source[0][ids],atol=2e-14,rtol=0)


def check_bone(test, name, item, base, archive):
    source = checked_ma(base,name+"/free/0.08/0.015.ma",item["source_sha256"])
    ref = load_ma(Member(base,name+"/free/0.08/0.ma"))
    row = item["rows"][0]
    output = checked_ma(archive,name+"/bumps.ma",row["sha256"])
    recipe = json.loads(archive.read(name+"/bumps.json"))
    rounded, _, digest = rounded_input(name)
    test.assertEqual(digest,item["rounded_sha256"])
    test.assertEqual((row["crossings"],row["abstract_betti"]),(0,[1,int(name=="pelvis"),0]))
    np.testing.assert_array_equal(output[1],source[1])
    np.testing.assert_array_equal(output[-1],source[-1])
    check_binding(test,output,ref,recipe)
    check_events(test,item,source,output,rounded,recipe["bone_diagonal"])


class BumpArchiveTests(unittest.TestCase):
    def test_every_stretch_in_both_archived_sheets(self):
        items = json.loads((STORE/"bump-fit.json").read_text())["bones"]
        with ZipFile(STORE/"detail-cleanup.zip") as base, ZipFile(STORE/"bump-fit.zip") as archive:
            for name,item in items.items():
                with self.subTest(bone=name):
                    check_bone(self,name,item,base,archive)
