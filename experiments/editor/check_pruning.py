"""Exercise the feature preview and verify its native export on every editor specimen."""
import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from model import CASES_BY_ID, load_ma, np, specimen
from pruning import catalogue, comparison, exported, removal


def audit(key):
    rows=catalogue(key)
    selected=tuple(sorted(r["id"] for r in rows if r["fraction"]<=.01))
    if key=="branch" and rows:
        selected=(rows[0]["id"],)
    frame=comparison(key,selected)
    model=removal(key,selected)[0]
    with TemporaryDirectory() as tmp:
        path=Path(tmp)/"result.ma"
        path.write_bytes(exported(key,selected,"ma")[1])
        for a,b in zip(model,load_ma(path)):
            np.testing.assert_array_equal(a,b)
    return dict(input_centres=len(specimen(key).model[0]),proposals=len(rows),selected=selected,
                removed_volume_fraction=frame["lost"]/frame["originalVoxels"],output=frame["after"]["metrics"])


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("output",type=Path)
    dest=cli.parse_args().output
    rows={key:audit(key) for key in CASES_BY_ID}
    dest.write_text(json.dumps(rows,indent=2,allow_nan=False)+"\n",encoding="utf8")
    print("Verified",len(rows),"native exports and default previews.")
