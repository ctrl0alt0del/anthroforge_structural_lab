"""Render the measured Markdown report as an offline HTML document with embedded plots."""
import base64
from pathlib import Path
from urllib.parse import urlsplit
from markdown_it import MarkdownIt

ROOT = Path(__file__).resolve().parents[2]
DOC = ROOT/"docs/phase2-results.md"
GITHUB = "https://github.com/ctrl0alt0del/anthroforge_structural_lab/blob/main/"


def report_body():
    parser = MarkdownIt().enable("table")
    tokens = parser.parse(DOC.read_text(encoding="utf8"))
    for block in tokens:
        for token in block.children or []:
            if token.type == "image":
                data = (DOC.parent/token.attrGet("src")).read_bytes()
                token.attrSet("src","data:image/png;base64,"+base64.b64encode(data).decode())
            if token.type == "link_open" and not urlsplit(token.attrGet("href")).scheme:
                file = (DOC.parent/token.attrGet("href")).resolve().relative_to(ROOT)
                token.attrSet("href",GITHUB+file.as_posix())
    return parser.renderer.render(tokens,parser.options,{})


if __name__=="__main__":
    template = Path(__file__).with_name("report.html").read_text(encoding="utf8")
    body = report_body().replace("<table>","<div class='table-scroll'><table>").replace("</table>","</table></div>")
    DOC.with_suffix(".html").write_bytes(template.replace("<!-- report -->",body).encode("utf8"))
