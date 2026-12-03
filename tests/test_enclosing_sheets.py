"""Exercise one-sided coverage, the junction bound and source-face certificates."""
import importlib.util
import io
import json
import sys
import unittest
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"experiments/sheet_simplification"))
FOLDER = ROOT/"benchmarks/phase3-1"


class EnclosureArchive(unittest.TestCase):
    def test_matrix_contains_every_archived_run(self):
        summary = json.loads((FOLDER/"enclosure.json").read_text())
        kinds = {"Enclosing","Collapse","Quadric","SourceCover","Combined"}
        with ZipFile(FOLDER/"enclosure.zip") as archive:
            for name,record in summary["bones"].items():
                rows = record["rows"]
                self.assertEqual({(r["kind"],r["level"]) for r in rows},{(m,t) for m in kinds for t in summary["levels"]})
                for entry in rows:
                    data=archive.read(name+"/"+entry["file"])
                    self.assertEqual(sha256(data).hexdigest(),entry["sha256"])
                    self.assertEqual(int(data.splitlines()[0].split()[2]),entry["triangles"])
        self.assertEqual(summary["replay"]["new_geometries_and_measurements_identical"],24)

    def test_cover_witnesses_stay_on_retained_source_faces(self):
        with ZipFile(FOLDER/"enclosure.zip") as archive:
            for member in (n for n in archive.namelist() if n.endswith(".npz")):
                with np.load(io.BytesIO(archive.read(member))) as values:
                    ids,owner=values["source_face_ids"],values["witness_source_face_ids"]
                    self.assertTrue(np.isin(owner,ids).all())
                    self.assertEqual(len(np.unique(ids)),len(ids))
                    self.assertLessEqual(ids.max(),len(owner)-1)


@unittest.skipUnless(importlib.util.find_spec("shapely"),"Optional enclosing experiment dependencies")
class EnclosureGeometry(unittest.TestCase):
    def test_concave_notch_enclosed_and_opening_retained(self):
        from shapely import Polygon
        from enclosing import enclosing_polygon
        hole=[(1,1),(2,1),(2,2),(1,2)]
        base=Polygon([(0,0),(5,0),(5,5),(3,5),(3,3),(2.8,5),(0,5)],holes=[hole])
        out=enclosing_polygon(base,.3,.05)
        self.assertLess(base.difference(out).area,1e-12)
        self.assertLessEqual(out.area,base.area*1.05)
        self.assertLessEqual(Polygon(hole).intersection(out).area,.05)

    def test_junction_bound_excludes_outer_perimeter(self):
        from sheet_cover import junction_floor
        fan=np.array([[0,1,2],[0,1,3],[0,1,4]])
        self.assertEqual(junction_floor(fan),dict(junction_arcs=1,face_floor=1))
