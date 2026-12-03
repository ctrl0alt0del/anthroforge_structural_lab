"""Check rounded shared seams, cumulative fit and the complete replayed results."""
import hashlib
import json
from pathlib import Path
import sys
import unittest
from zipfile import Path as Member, ZipFile
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
STORE = ROOT / "benchmarks/phase3-1"
sys.path.insert(0, str(ROOT / "experiments/sheet_simplification"))
from common import incidence, load_ma
from turn_audit import expand, physical_turns
from turn_controls import regular_controls, turn_limits, worsening
from turn_fillet import initial, proposal


def apply_weights(rows, values):
    return np.array([sum(w * values[j] for j, w in row) for row in rows])


class CornerOperationTests(unittest.TestCase):
    def test_split_shared_by_three_pages_has_one_index_per_sample(self):
        faces = np.array([[0,1,3],[1,2,3],[0,1,4],[1,2,4],[0,1,5],[1,2,5]])
        result = proposal(initial(6,faces), (0,1,2), np.array([.3,.3]), 4)
        path = expand([0,1,2],result.chains)
        e, _, n = incidence(result.faces)
        degrees = dict(zip(map(tuple,e),n))
        self.assertEqual([degrees[tuple(sorted(pair))] for pair in zip(path,path[1:])], [3]*6)
        np.testing.assert_allclose(result.blend.sum(axis=1), 1.)
        np.testing.assert_allclose(result.source.sum(axis=1), 1.)

    def test_branch_and_point_contact_cannot_slide(self):
        f = np.array([[0,1,2],[1,0,3],[0,1,4],[0,5,6]])
        movable = regular_controls(np.ones((7,3)), f)
        self.assertFalse(movable[0])
        self.assertFalse(movable[1])

    def test_guard_recognizes_an_existing_acute_turn_getting_sharper(self):
        v = np.array([[0.,0,0],[1.,0,0],[.2,.4,0]])
        limits = turn_limits(v, [np.arange(3)])
        self.assertFalse(len(worsening(v,limits)))
        v[2,1] *= .5
        self.assertTrue(len(worsening(v,limits)))

    def test_fixed_scale_measure_is_invariant_to_subdividing_a_chord(self):
        v = np.array([[0.,0,0],[.2,0,0],[.2,.2,0]])
        subdivided = np.vstack((v[0], (v[0]+v[1])/2, v[1:]))
        np.testing.assert_allclose(physical_turns(v,v,1.), physical_turns(subdivided,subdivided,1.))


def check_binding(test, out, original, recipe):
    cage = np.asarray(recipe["cage"])
    weights = recipe["mesh_weights"]
    fields = np.column_stack((out[0],out[-1]))
    np.testing.assert_allclose(apply_weights(weights,cage), fields, rtol=0, atol=2e-14)
    before = apply_weights(recipe["source_map"],np.column_stack((original[0],original[-1])))
    cap = .015 * recipe["bone_diagonal"] + 2e-12
    test.assertLessEqual(np.linalg.norm(fields[:,:3]-before[:,:3],axis=1).max(),cap)
    test.assertLessEqual(np.abs(fields[:,3]-before[:,3]).max(),cap)
    for weights_row, source_row in zip(weights,recipe["source_map"]):
        for row in (weights_row, source_row):
            test.assertAlmostEqual(sum(w for _,w in row),1.)
            test.assertTrue(all(w>=0 for _,w in row))


def check_report(test, archive, original, name, score):
    member = name+"/"+score["stage"]
    out = load_ma(Member(archive,member+".ma"))
    digest = hashlib.sha256(archive.read(member+".ma")).hexdigest()
    test.assertEqual(score["sha256"],digest)
    test.assertEqual(len(out[1]),score["triangles"])
    test.assertEqual(score["crossings"],0)
    test.assertEqual(score["abstract_betti"],[1,int(name=="pelvis"),0])
    recipe = json.loads(archive.read(member+".json"))
    test.assertEqual(sum(s["sharp"] for s in recipe["strokes"]),score["sharp"])
    check_binding(test,out,original,recipe)


class CornerArchiveTests(unittest.TestCase):
    def test_every_published_fit_and_its_source_correspondence(self):
        manifest = json.loads((STORE/"turn-fit.json").read_text())
        with ZipFile(STORE/"turn-fit.zip") as result, ZipFile(STORE/"detail-cleanup.zip") as starting:
            for name,b in manifest["bones"].items():
                raw = starting.read(name+"/free/0.08/0.015.ma")
                self.assertEqual(b["source_sha256"],hashlib.sha256(raw).hexdigest())
                original = load_ma(Member(starting,name+"/free/0.08/0.ma"))
                for score in b["rows"]:
                    with self.subTest(bone=name,stage=score["stage"]):
                        check_report(self,result,original,name,score)
