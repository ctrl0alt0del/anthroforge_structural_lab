"""Verify the marked geometry, constrained relaxation, flap proof and editable replay."""
import json
import sys
import unittest
from pathlib import Path
from zipfile import ZipFile
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"experiments/sheet_simplification"))
from common import checked_ma
from detail_run import STORE
from seam_flap import closure, collapse_certificate
from seam_relax import ball_constraint, oriented_areas
from seam_study import heights, load_study


def verify_pairs(test, faces, deleted, pairs):
    active = closure(faces)
    kept = closure(np.delete(faces,deleted,axis=0))
    for lower,upper in pairs:
        lower,upper = tuple(lower),tuple(upper)
        neighbors = {c for c in active if len(c)==len(lower)+1 and set(lower).issubset(c)}
        test.assertEqual(neighbors,{upper})
        test.assertTrue({lower,upper}.isdisjoint(kept))
        active.difference_update((lower,upper))
    test.assertEqual(active,kept)


def verify_mapping(test, mesh, recipe, base):
    ids,faces = np.array(recipe["source_vertices"]), np.array(recipe["source_faces"])
    np.testing.assert_array_equal(ids[mesh[1]],base[1][faces])
    np.testing.assert_array_equal(mesh[-1],base[-1][ids])
    cage = np.array(recipe["cage"])
    vertices = [sum(w*cage[i] for i,w in row) for row in recipe["mesh_weights"]]
    np.testing.assert_allclose(vertices,np.column_stack((mesh[0],mesh[-1])),rtol=0,atol=2e-14)
    return ids


def verify_stage(test, row, study, archive):
    key = "pelvis/"+row["stage"]
    model = checked_ma(archive,key+".ma",row["sha256"])
    ids = verify_mapping(test,model,json.loads(archive.read(key+".json")),study["base"])
    xyz = study["base"][0].copy()
    xyz[ids] = model[0]
    travel = np.linalg.norm(xyz[ids]-study["ref"][0][ids],axis=1).max()/study["diagonal"]
    test.assertAlmostEqual(travel,row["travel"])
    test.assertLessEqual(travel,row["limit"]+1e-11)
    check = heights(xyz,study["base"][0],study["marks"]["sites"],study["camera"],study["diagonal"])
    for name in check:
        test.assertAlmostEqual(check[name]["height"],row["sites"][name]["height"])
    test.assertEqual((row["crossings"],row["abstract_betti"]),(0,[1,1,0]))


class SharedMotionTests(unittest.TestCase):
    def test_both_constraint_jacobians(self):
        rng = np.random.default_rng(81)
        tri,weights = rng.random((4,3,3)),rng.random((4,3,2))
        x = rng.normal(size=6)*.01
        for c in (ball_constraint(tri[:,0],weights[:,1]),oriented_areas(tri,weights,tri,.1)):
            diff = [(c["fun"](x+d)-c["fun"](x-d))/(2e-6) for d in 1e-6*np.eye(len(x))]
            np.testing.assert_allclose(c["jac"](x),np.column_stack(diff),rtol=1e-7,atol=1e-8)

    def test_patch_bridging_existing_vertices_cannot_retract_onto_them(self):
        patch = np.array([[0,1,2]])
        carrier = np.array([[0,3,4],[1,5,6],[2,7,8]])
        self.assertIsNone(collapse_certificate(patch,carrier))

    def test_archived_meshes_and_relative_collapse_certificate(self):
        study = load_study()
        scores = json.loads((STORE/"seam-relax.json").read_text())
        self.assertEqual(scores["source_sha256"],study["sha256"])
        flap = scores["flap"]
        verify_pairs(self,study["base"][1],flap["faces"],flap["collapses"])
        with ZipFile(STORE/"seam-relax.zip") as archive:
            for row in scores["rows"]:
                with self.subTest(stage=row["stage"]):
                    verify_stage(self,row,study,archive)
