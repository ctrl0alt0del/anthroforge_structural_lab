"""Apply GCC syntax fixes and an opt-in fixed interface to the pinned research checkout."""
import re
import subprocess
import sys
from pathlib import Path

REV = "535ad6b266c5cd5550e17a18d2c56cf0bd0f0c51"


def gcc_syntax(text):
    text = re.sub(r"(?<!typename )\bMesh::([A-Za-z]+_range::const_iterator)", r"typename Mesh::\1", text)
    text = re.sub(r"(?<!typename )\bMesh::Property_map<", r"typename Mesh::template Property_map<", text)
    return re.sub(r"([.>])(add_property_map|property_map)<", r"\1template \2<", text)


def patch_header(file, root):
    raw = subprocess.check_output(["git", "-C", str(root), "show", "HEAD:"+file.relative_to(root).as_posix()])
    text = gcc_syntax(raw.decode()).replace("gen(time(NULL))","gen(3101)").replace("srand(time(NULL))","srand(3101)")
    if file.name == "minangle_remesh_impl.h":
        mark = "if (!remesh_->is_collapsable(hd, np)) {"
        assert text.count(mark) == 1
        guard = "const auto& m = remesh_->get_mesh();\n    if (phase31_lock_boundary && (m.is_border(m.source(hd)) || m.is_border(m.target(hd)) || fixed(m.point(m.source(hd))) || fixed(m.point(m.target(hd))))) return remesh_->get_null_vertex();\n    "
        text = text.replace(mark, guard+mark)
    file.write_bytes(text.encode())


def prepare(root):
    head = subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()
    if head != REV:
        raise ValueError("Unexpected Hu source revision.")
    for file in (root/"src/internal/minangle_remeshing").glob("*.h"):
        patch_header(file, root)


if __name__ == "__main__":
    prepare(Path(sys.argv[1]))
