"""Render medial geometry for the two linked sheet comparison pages."""
import base64
from pathlib import Path
import numpy as np
from common import incidence

HERE = Path(__file__).parent


def encoded(a, dtype):
    return base64.b64encode(np.ascontiguousarray(a,dtype=dtype).tobytes()).decode()


def display(model):
    v,f,_,_,_ = model
    if len(v)>65535:
        raise ValueError("The atlas index type cannot hold this mesh")
    e,_,n = incidence(f)
    return dict(v=encoded(v,"<f4"),f=encoded(f,"<u2"),rim=encoded(e[n==1],"<u2"),j=encoded(e[n>2],"<u2"))


def render_page(template,script,payload,target):
    read = lambda filename:(HERE/filename).read_text(encoding="utf8")
    markup = read(template).replace("/*STYLE*/",read("sheet.css").strip())
    javascript = read("sheet_view.js")+read(script)
    target.write_text(markup.replace("/*DATA*/",payload).replace("/*VIEWER*/",javascript),encoding="utf8")
