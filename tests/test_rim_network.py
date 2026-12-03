"""Exercise native curve attachments and reopen every reconstructed patch network."""
import hashlib
import io
import json
from pathlib import Path
import sys
import unittest
from zipfile import ZipFile

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
FOLDER = ROOT / "benchmarks/phase3-1"
sys.path.insert(0, str(ROOT / "experiments/sheet_simplification"))
from rim_constraints import split_collisions
from rim_disks import boundary
from rim_fair import stroke_update
from rim_graph import point_contacts
from rim_islands import repair
from rim_lobes import attached_disk


class RimGeometryTests(unittest.TestCase):
    def test_two_loops_cannot_bound_one_disk_chart(self):
        with self.assertRaisesRegex(ValueError, "more than one boundary"):
            boundary([(0, 1), (1, 2), (2, 0), (3, 4), (4, 5), (5, 3)])

    def test_point_contact_survives_between_two_fans(self):
        faces = np.array([[0, 1, 2], [0, 2, 3], [0, 4, 5], [0, 5, 6]])
        self.assertEqual(point_contacts(faces), {0})

    def test_parallel_curves_keep_distinct_controls(self):
        paths = [np.array([0, 1, 2]), np.array([0, 3, 2])]
        self.assertEqual(split_collisions(paths, {0, 2}), {1, 3})

    def test_disconnected_attachment_is_not_a_removable_disk(self):
        fin = np.array([[0, 1, 2]])
        self.assertTrue(attached_disk(fin, np.array([[0, 1, 3]])))
        self.assertTrue(attached_disk(fin, np.array([[0, 3, 4]])))
        self.assertFalse(attached_disk(fin, np.array([[0, 3, 4], [1, 4, 5]])))

    def test_open_rims_of_an_annulus_remain(self):
        points = np.array([[s * x, s * y, 0] for s in [2., 1.] for x, y in [(0, 1), (1, 0), (0, -1), (-1, 0)]])
        faces = np.array([tri for i in range(4) for j in [(i + 1) % 4] for tri in [(i, j, i + 4), (j, j + 4, i + 4)]])
        output, notes = repair((points, faces, [], [], np.ones(8)), 5.)
        np.testing.assert_array_equal(output, faces)
        self.assertEqual([n["status"] for n in notes], ["open rim only"] * 2)

    def test_fairing_straight_segment_and_zigzag(self):
        straight = np.array([[0., 0, 0], [1., 0, 0], [2., 0, 0]])
        np.testing.assert_allclose(stroke_update(straight, 1.), 0)
        bent = straight.copy()
        bent[1, 2] = .4
        delta = stroke_update(bent, 1.)[0]
        self.assertLess(abs((bent[1] + delta)[2]), .4)


def mesh_data(archive, name):
    lines = archive.read(name).splitlines()
    vertices, _, faces = map(int, lines[0].split())
    positions = np.array([line.split()[1:] for line in lines[1:vertices + 1]], dtype=float)
    return positions, lines[-faces:]


def check_shared_paths(test, curves):
    retained = set(curves["vertex_ids"])
    loops = curves["patch_loops"]
    planned = {}
    for patch, loop in enumerate(loops):
        for a, b in zip(loop, loop[1:] + loop[:1]):
            planned.setdefault(tuple(sorted((a, b))), []).append(patch)
    for curve in curves["curves"]:
        ids = curve["points"]
        test.assertTrue(set(ids) <= retained)
        for a, b in zip(ids, ids[1:]):
            owners = planned.pop(tuple(sorted((a, b))))
            test.assertEqual(owners, curve["patches"])
            test.assertEqual(curve["kind"], {1: "rim", 2: "chart interface"}.get(len(owners), "junction"))
    test.assertFalse(planned)


def check_lineage(test, archive, folder):
    curves = json.loads(archive.read(folder + "curves.json"))
    net, faces = mesh_data(archive, folder + "net.ma")
    _, angular = mesh_data(archive, folder + "angular.ma")
    _, fitted = mesh_data(archive, folder + "fit.ma")
    test.assertEqual(faces, angular)
    np.testing.assert_array_equal(net[curves["vertex_ids"], :3], curves["xyz"])
    np.testing.assert_array_equal(net[curves["vertex_ids"], 3], curves["radii"])
    with np.load(io.BytesIO(archive.read(folder + "mapping.npz"))) as mapping:
        test.assertEqual(len(mapping["chart_for_face"]), len(fitted))
        test.assertEqual(len(mapping["source_chart_for_face"]), len(faces))
        np.testing.assert_array_equal(np.unique(mapping["chart_for_face"]), np.arange(len(curves["patch_loops"])))
    check_shared_paths(test, curves)


class RimArchiveTests(unittest.TestCase):
    def test_every_candidate_has_shared_controls_and_verified_output(self):
        manifest = json.loads((FOLDER / "rim-network.json").read_text())
        self.assertEqual(manifest["replayed_candidates"], 10)
        with ZipFile(FOLDER / "rim-network.zip") as archive:
            for bone, record in manifest["bones"].items():
                for row in record["rows"]:
                    with self.subTest(bone=bone, scale=row["setting"]):
                        folder = f"{bone}/{row['setting']}/"
                        content = archive.read(folder + "sheet.ma")
                        self.assertEqual(hashlib.sha256(content).hexdigest(), row["sha256"])
                        self.assertEqual(int(content.splitlines()[0].split()[2]), row["triangles"])
                        self.assertEqual(row["abstract_betti"], [1, int(bone == "pelvis"), 0])
                        self.assertEqual((row["crossings"], row["free_edges"], row["isolated"]), (0, 0, 0))
                        check_lineage(self, archive, folder)
