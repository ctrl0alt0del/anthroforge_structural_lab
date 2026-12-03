"""Execute the headless author code in isolated processes on prepared patches (Linux/WSL)."""
import json
import subprocess
import sys
from pathlib import Path


def execute(executable, root, job):
    key, tol, mode = job
    output = root/(key+"-"+str(tol)+"-"+mode)
    with Path(str(output)+".log").open("wb") as log:
        result = subprocess.run([executable,root/(key+".off"),str(output)+".off",str(tol),mode],
                                stdout=log,stderr=subprocess.STDOUT,timeout=180)
    return dict(key=key,tolerance=tol,mode=mode,exit=result.returncode)


def run_jobs(executable, root):
    results = []
    for job in json.loads((root/"jobs.json").read_text()):
        try:
            results.append(execute(executable,root,job))
        except subprocess.TimeoutExpired:
            results.append(dict(key=job[0],tolerance=job[1],mode=job[2],exit="timeout"))
    (root/"status.json").write_text(json.dumps(results))


if __name__ == "__main__":
    run_jobs(Path(sys.argv[1]).resolve(),Path(sys.argv[2]))
