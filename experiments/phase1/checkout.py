"""Check out pinned upstream sources in an empty user-selected build directory."""
import argparse
import json
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent


def checkout(url, revision, folder):
    if folder.exists():
        raise FileExistsError(folder)
    subprocess.run(["git","clone","--no-checkout",url,str(folder)], check=True)
    subprocess.run(["git","-C",str(folder),"checkout","--detach",revision], check=True)
    subprocess.run(["git","-C",str(folder),"submodule","update","--init","--recursive"], check=True)


def patch(folder, name):
    subprocess.run(["git","-C",str(folder),"apply",str(HERE/"patches"/(name+".patch"))], check=True)


def prepare(root):
    manifest = json.loads((HERE/"upstream.json").read_text())
    for name, folder in [("qmat","QMAT"),("matfp","MATFP"),("mattopo","MATTopo"),("libmat","MATTopo/extern/libmat")]:
        config = manifest[name]
        checkout(config["url"], config["commit"], root/folder)
        patch(root/folder, name)
    for name, (url, revision) in manifest["matfp"]["extern"].items():
        checkout(url, revision, root/"MATFP"/"extern"/name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    prepare(parser.parse_args().directory)
