"""Publish the paired reports with the Phase 2 offline illustration viewer."""
import sys
from pathlib import Path
from tempfile import NamedTemporaryFile

from publish_trial import SITE

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"experiments/phase2"))
import render_report


def render(name, title):
    render_report.DOC = ROOT/"docs"/(name+".md")
    body = render_report.report_body()
    body = body.replace("<table>","<div class='table-scroll'><table>").replace("</table>","</table></div>")
    template = Path(render_report.__file__).with_name("report.html").read_text(encoding="utf8")
    template = template.replace("<title>Phase 2 results","<title>"+title)
    return template.replace("<!-- report -->",body).encode("utf8")


def publish(path, content):
    path.parent.mkdir(parents=True,exist_ok=True)
    with NamedTemporaryFile(dir=path.parent,delete=False,buffering=0) as temp:
        pending = Path(temp.name)
        try:
            for i in range(0,len(content),1024):
                temp.write(content[i:i+1024])
        except OSError:
            temp.close()
            pending.unlink()
            raise
    pending.replace(path)


if __name__=="__main__":
    for name,title,alias in [("phase2-results","Phase 2 results","phase2"),("guided-pilot","Guided simplification","guided-pilot")]:
        content = render(name,title)
        publish(ROOT/"docs"/(name+".html"),content)
        publish(SITE/(alias+".html"),content)
