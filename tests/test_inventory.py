import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import inventory

class InventoryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.base = Path(self.temp.name)
        self.root = self.base / 'inventory'
        self.mesh = self.base / 'bone.obj'
        self.mesh.write_text('v 0 0 0\n', encoding='utf-8')
    def tearDown(self):
        self.temp.cleanup()
    def add(self, specimen_id='rib'):
        return inventory.register(self.root, 'rib', specimen_id, self.mesh, 'mm', 'test fixture only')
    def test_copy_and_resolve(self):
        record = self.add()
        path = inventory.resolve(self.root, 'rib')
        self.assertEqual(path.read_bytes(), self.mesh.read_bytes())
        self.assertIn(record['sha256'], path.name)
        self.mesh.write_text('changed', encoding='utf-8')
        self.assertNotEqual(path.read_bytes(), self.mesh.read_bytes())
    def test_no_overwrite(self):
        record = self.add()
        self.assertEqual(record, self.add())
        self.mesh.write_text('different', encoding='utf-8')
        with self.assertRaises(ValueError): self.add()
        self.assertEqual(inventory.read_record(self.root, 'rib'), record)
        self.assertNotEqual(self.add('rib-v2')['sha256'], record['sha256'])
    def test_detect_corruption(self):
        self.add()
        inventory.resolve(self.root, 'rib').write_bytes(b'corrupted')
        with self.assertRaises(ValueError): inventory.resolve(self.root, 'rib')
        self.assertEqual(len(inventory.inventory_status(self.root)['errors']), 1)
    def test_empty_and_invalid(self):
        self.assertEqual(inventory.inventory_status(self.root)['pending_kinds'], list(inventory.KINDS))
        with self.assertRaises(ValueError): self.add('../escape')
        self.mesh.write_bytes(b'')
        with self.assertRaises(ValueError): self.add()
    def test_same_bytes_dedup(self):
        self.add(); self.add('rib-second')
        self.assertEqual(inventory.resolve(self.root,'rib'),inventory.resolve(self.root,'rib-second'))

if __name__ == '__main__': unittest.main()
