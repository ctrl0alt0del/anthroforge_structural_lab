"""Check physical island admission, fitted chords and all replayed atlas settings."""
import hashlib
import importlib.util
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
from detail_curves import minimum_links, protected_indices
from detail_islands import remove_pages, wire_groups


def many_sided_flap():
    carrier = [[0, 0, 0], [-1, -1, 0], [1, -1, 0], [1, 1, 0], [-1, 1, 0]]
    phi = np.linspace(np.pi, 3*np.pi, 13)[1:-1]
    x, y = .02*(1 + np.cos(phi)), .02*np.sin(phi)
    ring = np.column_stack((x, y, .05*x))
    points = np.vstack((carrier, ring))
    faces = [(0, i, i % 4 + 1) for i in range(1, 5)]
    faces += [(0, i, i + 1) for i in range(5, len(points) - 1)]
    return points, np.array(faces), [], [], np.ones(len(points))


class DetailGeometryTests(unittest.TestCase):
    @unittest.skipUnless(importlib.util.find_spec("igl"), "libigl required for surface support")
    def test_physically_small_flap_with_twelve_edges(self):
        model = many_sided_flap()
        ids, log = remove_pages(model, .045, .03)
        self.assertEqual(len(log), 1)
        np.testing.assert_array_equal(ids, np.arange(4))
        wire = incidence(model[1][4:])
        self.assertEqual(sum(wire[-1] == 1), 12)

    def test_small_hole_is_not_a_removable_page(self):
        v = np.array([[s*x, s*y, 0] for s in (.02, .01) for x, y in [(0,1),(1,0),(0,-1),(-1,0)]])
        f = np.array([p for i in range(4) for j in [(i+1)%4] for p in [(i,j,i+4),(j,j+4,i+4)]])
        ids, log = remove_pages((v, f, [], [], np.ones(8)), .08, .03)
        self.assertFalse(log)
        self.assertEqual(len(ids), len(f))
        self.assertEqual(len(wire_groups(v, f[ids])), 2)

    def test_shallow_alternating_turns_fit_one_chord(self):
        path = np.arange(11)
        v = np.column_stack((path*.01, np.zeros(11), .001*(-1.)**path))
        self.assertEqual(minimum_links(v, v, np.ones(11), path, .003), [0,10])

    def test_sustained_right_angle_is_an_anchor(self):
        v = np.array([[x*.01,0,0] for x in range(11)] + [[.1,y*.01,0] for y in range(1,11)])
        self.assertIn(10, protected_indices(v, np.arange(len(v)), set(), 1.))


def check_curves(test, model, lineage, row):
    xyz, faces, free, isolated, radius = model
    values = np.column_stack((xyz, radius))
    edges, _, n = incidence(faces)
    remaining = {tuple(e): deg for e, deg in zip(edges[n != 2], n[n != 2])}
    for c in lineage["curves"]:
        for a, b, path, weights in zip(c["controls"], c["controls"][1:], c["vertices"], c["weights"]):
            test.assertEqual((a, b), (path[0], path[-1]))
            target = values[a] + np.array(weights)[:, None] * (values[b] - values[a])
            np.testing.assert_allclose(values[path], target, rtol=0., atol=2e-14)
            for pair in zip(path, path[1:]):
                test.assertEqual(remaining.pop(tuple(sorted(pair))), c["incidence"])
    test.assertFalse(remaining)
    test.assertEqual((len(free), len(isolated), len(faces)), (0, 0, row["triangles"]))


def check_origin(test, model, lineage, original):
    face_ids = lineage["baseline_faces"]
    kept = original[1][face_ids]
    indexed = np.asarray(lineage["baseline_vertices"])[model[1]]
    np.testing.assert_array_equal(np.sort(indexed, axis=1), np.sort(kept, axis=1))
    removed = []
    for page in lineage["removals"]:
        removed.extend(page["faces"])
        degrees = incidence(original[1][page["faces"]])[2]
        test.assertTrue((degrees == 1).any() and degrees.max() <= 2)
    test.assertEqual(sorted(face_ids + removed), list(range(len(original[1]))))


def check_row(test, z, name, row, original):
    folder = name + "/" + row["key"]
    content = z.read(folder + ".ma")
    test.assertEqual(hashlib.sha256(content).hexdigest(), row["sha256"])
    test.assertEqual(row["crossings"], 0)
    test.assertEqual(row["abstract_betti"], [1, int(name == "pelvis"), 0])
    if row["policy"] == "bounded":
        for v in row["baseline"]["views"]:
            test.assertLessEqual(max(v["missing"], v["added"]), .02 + 1e-12)
    lineage = json.loads(z.read(folder + ".json"))
    model = load_ma(Member(z, folder + ".ma"))
    check_curves(test, model, lineage, row)
    check_origin(test, model, lineage, original)


class DetailArchiveTests(unittest.TestCase):
    def test_replayed_matrix_and_all_fitted_curve_samples(self):
        manifest = json.loads((STORE / "detail-cleanup.json").read_text())
        self.assertEqual(manifest["verified_meshes"], 48)
        with ZipFile(STORE / "detail-cleanup.zip") as z, ZipFile(STORE / "rim-network.zip") as source:
            for name, record in manifest["bones"].items():
                original = load_ma(Member(source, name + "/0.05/sheet.ma"))
                self.assertEqual(len({r["key"] for r in record["rows"]}), 24)
                for row in record["rows"]:
                    with self.subTest(bone=name, key=row["key"]):
                        check_row(self, z, name, row, original)
