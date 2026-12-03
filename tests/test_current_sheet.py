"""Regress structural curve ownership, source correspondence and standalone lower-dimensional cells."""
import json
import sys
import unittest
from pathlib import Path
from zipfile import ZipFile
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "experiments/sheet_simplification"))
from common import checked_ma, incidence
from sheet_benchmark import CASES, STORE, check_controls, read_source
from sheet_guard import qualifies
from simplify_sheet import simplify


def verify_edges(test, model, curves):
    edges, _, degree = incidence(model[1])
    expected = {tuple(e): int(n) for e, n in zip(edges, degree) if n != 2}
    actual = {}
    for curve in curves:
        for ids, counts in zip(curve["vertices"], curve["incidence"], strict=True):
            for a, b, n in zip(ids[:-1], ids[1:], counts, strict=True):
                edge = tuple(sorted((a, b)))
                test.assertNotIn(edge, actual)
                actual[edge] = n
    test.assertEqual(expected, actual)


def verify_lineage(source, output, record):
    representatives = np.arange(len(source[0]))
    for removed, survivor in reversed(record["edge_contractions"]):
        representatives[removed] = representatives[survivor]
    original_faces = source[1][record["source_faces"]]
    ids = np.asarray(record["source_vertices"])
    np.testing.assert_array_equal(representatives[original_faces], ids[output[1]])


class CurrentSheetTests(unittest.TestCase):
    def test_guided_contraction_charges_travel_across_either_boundary(self):
        from sheet_reduce import SheetContractions
        xyz = np.array([[0.,0.,0.],[1.,0.,0.],[0.,2.,0.]])
        model = xyz,np.array([[0,1,2]]),[],[],np.ones(3)
        policy = SheetContractions(model,.05,set())
        cost = policy.cost(0,1)
        for labels in ([[0,0],[1,0],[0,0]], [[0,0],[0,1],[0,0]]):
            policy.labels = np.array(labels)
            self.assertAlmostEqual(policy.cost(0,1),1.)
            self.assertAlmostEqual(policy.cost(0,2),2*cost)

    def test_replay_geometry_bindings_and_lineage(self):
        summary = json.loads((STORE / "current-sheet.json").read_text())["cases"]
        with ZipFile(STORE / "current-sheet.zip") as archive:
            for name in CASES:
                with self.subTest(name=name):
                    digest, _, raw = read_source(name)
                    model = checked_ma(archive, name + "/sheet.ma", summary[name]["sha256"])
                    record = json.loads(archive.read(name + "/sheet.json"))
                    self.assertEqual(record["source_sha256"], digest)
                    self.assertTrue(qualifies(record["attempts"][-1], record["tolerance"]))
                    verify_edges(self, model, record["curves"])
                    verify_lineage(raw, model, record)
                    self.assertEqual(check_controls(model, record["curves"]), summary[name]["controls"])

    def test_wires_and_isolated_spheres_survive(self):
        xyz = np.array([[0,0,0],[1,0,0],[1,1,0],[0,1,0],[0,0,1],[2,2,2]], float)
        raw = xyz, np.array([[0,1,2],[0,2,3]]), np.array([[0,4]]), np.array([5]), np.arange(6) / 10
        out, record = simplify(raw, .03, 3.)
        ids = np.asarray(record["source_vertices"])
        np.testing.assert_array_equal(ids[out[2]], raw[2])
        np.testing.assert_array_equal(ids[out[3]], raw[3])
        protected = np.union1d(out[2], out[3])
        np.testing.assert_array_equal(out[0][protected], raw[0][ids[protected]])
        np.testing.assert_array_equal(out[-1][protected], raw[-1][ids[protected]])

    def test_distance_radius_and_openings_each_gate_acceptance(self):
        ok = dict(position=.04, radius=.04, crossings=0, openings_blocked=0)
        for key, value in (("position", .051), ("radius", .051), ("crossings", 1), ("openings_blocked", 1)):
            self.assertFalse(qualifies({**ok, key:value}, .05))
