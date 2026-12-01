#!/usr/bin/env python3
"""Content-addressed, append-only inventory; no third-party dependencies."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1] / 'inventory'
KINDS = ('rib', 'femur', 'scapula', 'pelvis')
EXTENSIONS = {'.obj', '.stl', '.ply', '.off', '.msh', '.glb', '.gltf', '.vtk', '.vtp'}
ID = re.compile(r'[a-z0-9][a-z0-9_-]{0,79}\Z')
HEX = re.compile(r'[a-f0-9]{64}\Z')


def checked_id(value):
    if not ID.fullmatch(value):
        raise ValueError('ID must be 1–80 lowercase letters, numbers, underscores or hyphens')
    return value


def hash_file(path):
    digest = hashlib.sha256()
    size = 0
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b''):
            digest.update(chunk)
            size += len(chunk)
    return digest.hexdigest(), size


def object_path(root, digest, extension):
    if not HEX.fullmatch(digest) or extension not in EXTENSIONS:
        raise ValueError('invalid stored digest or extension')
    return root / 'objects' / 'sha256' / digest[:2] / (digest + extension)


def entry_path(root, specimen_id):
    return root / 'entries' / (checked_id(specimen_id) + '.json')


def write_once(path, data):
    """Publish a complete file atomically, without replacing an existing name."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(dir=path.parent, prefix='.stage-')
    temp = Path(temp_name)
    try:
        with os.fdopen(fd, 'wb') as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        try:
            os.link(temp, path)
        except FileExistsError:
            if path.read_bytes() != data:
                raise ValueError(f'immutable record already exists: {path.name}; choose a new ID')
    finally:
        temp.unlink(missing_ok=True)


def register(root, kind, specimen_id, source_file, units, provenance):
    if kind not in KINDS:
        raise ValueError(f'unknown kind: {kind}')
    specimen_id = checked_id(specimen_id)
    ext = source_file.suffix.lower()
    if ext not in EXTENSIONS:
        raise ValueError(f'unsupported mesh extension: {ext}')
    # glTF can refer to external resources, so require a self-contained mesh.
    if ext == '.gltf':
        raise ValueError('use GLB or another self-contained format instead of glTF')
    staging = root / 'objects' / 'sha256'
    staging.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(dir=staging, prefix='.stage-')
    temp = Path(name)
    try:
        with os.fdopen(fd, 'wb') as out, source_file.open('rb') as source:
            shutil.copyfileobj(source, out)
            out.flush()
            os.fsync(out.fileno())
        digest, size = hash_file(temp)
        if not size:
            raise ValueError('empty mesh file')
        record = dict(schema_version=1, id=specimen_id, kind=kind, sha256=digest,
                      size_bytes=size, extension=ext, original_filename=source_file.name,
                      units=units, provenance=provenance)
        encoded = (json.dumps(record, indent=2, sort_keys=True) + '\n').encode('utf-8')
        entry = entry_path(root, specimen_id)
        if entry.exists() and entry.read_bytes() != encoded:
            raise ValueError(f'immutable record already exists: {specimen_id}; choose a new ID')
        target = object_path(root, digest, ext)
        target.parent.mkdir(parents=True, exist_ok=True)
        try:
            os.link(temp, target)
        except FileExistsError:
            if hash_file(target) != (digest, size):
                raise ValueError(f'corrupt existing object: {target}')
        write_once(entry, encoded)
        return record
    finally:
        temp.unlink(missing_ok=True)


def read_record(root, specimen_id):
    record = json.loads(entry_path(root, specimen_id).read_text(encoding='utf-8'))
    if record.get('schema_version') != 1 or record.get('id') != specimen_id or record.get('kind') not in KINDS:
        raise ValueError(f'invalid inventory record: {specimen_id}')
    return record


def resolve(root, specimen_id):
    record = read_record(root, specimen_id)
    path = object_path(root, record['sha256'], record['extension'])
    if hash_file(path) != (record['sha256'], record['size_bytes']):
        raise ValueError(f'checksum or size mismatch: {specimen_id}')
    return path.resolve()


def inventory_status(root):
    records, errors = [], []
    for p in sorted((root / 'entries').glob('*.json')):
        try:
            record = read_record(root, p.stem)
            resolve(root, p.stem)
            records.append(record)
        except (OSError, ValueError, KeyError, TypeError) as exc:
            errors.append({'id': p.stem, 'error': str(exc)})
    present = {r['kind'] for r in records}
    return {'records': records, 'pending_kinds': [k for k in KINDS if k not in present], 'errors': errors}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT)
    sub = parser.add_subparsers(dest='command', required=True)
    add = sub.add_parser('add', help='register original bytes under a new immutable specimen ID')
    add.add_argument('kind', choices=KINDS)
    add.add_argument('file', type=Path)
    add.add_argument('--id', help='defaults to kind; use a different ID for another specimen/version')
    add.add_argument('--units', default='unknown', choices=['unknown','mm','cm','m','in'])
    add.add_argument('--provenance', default='', help='source, license, specimen details')
    get = sub.add_parser('resolve', help='print checksum-verified absolute asset path')
    get.add_argument('id')
    sub.add_parser('list', help='list registered assets, verification errors and pending kinds')
    check = sub.add_parser('verify', help='verify every record and referenced object')
    check.add_argument('--require-all', action='store_true')
    args = parser.parse_args()
    try:
        if args.command == 'add':
            print(json.dumps(register(args.root, args.kind, args.id or args.kind, args.file, args.units, args.provenance), indent=2))
        elif args.command == 'resolve':
            print(resolve(args.root, args.id))
        else:
            result = inventory_status(args.root)
            print(json.dumps(result, indent=2))
            if result['errors'] or (args.command == 'verify' and args.require_all and result['pending_kinds']):
                return 1
        return 0
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(f'inventory: {exc}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
