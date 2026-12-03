"""Run the local structural simplification editor from the Structural Lab root."""
import argparse
import gzip
import json
import mimetypes
import os
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from model import CASES_BY_ID, recipe, result, specimen
from display import inputs, section, view
from part_edit import part_operation
from pruning import catalogue, comparison, exported, selection, signature
from lab_service import ASSETS as STUDIO_ASSETS, studio_api

HERE = Path(__file__).resolve().parent
THREE = Path(os.environ.get("AFLAB_THREE",HERE/"node_modules/three"))
ASSETS = {"/":"pick.html","/terminal-trial":"features.html","/mesh-editor":"index.html",**{"/"+p:p for p in
          ("editor.css","editor.js","viewport.js","section.js","features.js","features.css","pick.js","pick.css","scapula-example.json","ridge-example.json","bump-example.json")}}
LIBRARIES = {"three.module.js":"build/three.module.js","three.core.js":"build/three.core.js",
             "OrbitControls.js":"examples/jsm/controls/OrbitControls.js"}
LOCK = threading.Lock()


def preview(key, request):
    base = recipe(key,request["base"])
    draft = recipe(key,request["draft"])
    vertex = request.get("focus")
    if vertex is not None and (type(vertex)!=int or not 0<=vertex<len(specimen(key).surface.vertices)):
        raise ValueError("Invalid section point.")
    sweep = bool(draft[1] and draft[1][-1][:2]==("smooth",(vertex,)) and request.get("sweep"))
    data = dict(output=view(key,draft),section=section(key,base,draft,vertex,sweep))
    if request.get("withBase"):
        data["base"] = view(key,base)
    return data


def feature_data(route, key, data):
    if route=="/api/features":
        response = dict(features=catalogue(key),signature=signature(key))
    else:
        ids = selection(key,data["features"])
        if route=="/api/prune-export":
            return exported(key,ids,data.get("format"))
        response = comparison(key,ids)
    return "application/json",json.dumps(response,separators=(",",":"),allow_nan=False).encode()


def part_response(route, key, data):
    response = part_operation(route,key,data)
    if isinstance(response,tuple):
        return response
    return "application/json",json.dumps(response,separators=(",",":"),allow_nan=False).encode()


def operation(route, data):
    if route.startswith("/api/lab/"):
        return studio_api(route,data)
    key = data["case"]
    if key not in CASES_BY_ID:
        raise ValueError("Unknown editor specimen.")
    if route in ("/api/part-input","/api/part-pick","/api/part-preview","/api/part-export"):
        return part_response(route,key,data)
    if route in ("/api/features","/api/prune","/api/prune-export"):
        return feature_data(route,key,data)
    if route=="/api/export":
        return "application/octet-stream",result(key,recipe(key,data["draft"]))[1]
    if route=="/api/input":
        return "application/json",json.dumps(inputs(key),separators=(",",":"),allow_nan=False).encode()
    return legacy_preview(route,key,data)


def legacy_preview(route, key, data):
    if route!="/api/preview":
        raise ValueError("Unknown editor operation.")
    return "application/json",json.dumps(preview(key,data),separators=(",",":"),allow_nan=False).encode()


def asset_path(url):
    parts = urlsplit(url)
    route = parts.path
    if route=="/" and not ({"example","case"} & parse_qs(parts.query).keys()):
        return STUDIO_ASSETS["/studio/index.html"]
    if route=="/feature-editor":
        return HERE/"pick.html"
    if route in STUDIO_ASSETS:
        return STUDIO_ASSETS[route]
    if route in ASSETS:
        return HERE/ASSETS[route]
    if route.startswith("/lib/") and route[5:] in LIBRARIES:
        return THREE/LIBRARIES[route[5:]]
    return None


class Editor(BaseHTTPRequestHandler):
    def send_bytes(self, status, kind, data):
        compress = "gzip" in self.headers.get("Accept-Encoding","") and len(data)>12000
        body = gzip.compress(data,compresslevel=1) if compress else data
        self.send_response(status)
        self.send_header("Content-Type",kind)
        self.send_header("Content-Length",str(len(body)))
        self.send_header("Cache-Control","no-cache")
        if compress:
            self.send_header("Content-Encoding","gzip")
        self.end_headers()
        try:
            self.wfile.write(body)
        except (ConnectionError,BrokenPipeError):
            pass

    def do_GET(self):
        path = asset_path(self.path)
        if path is None:
            return self.send_error(404)
        if not path.is_file():
            return self.send_error(503,"Missing local asset. See experiments/editor/README.md for setup.")
        self.send_bytes(200,mimetypes.guess_type(path)[0] or "application/octet-stream",path.read_bytes())

    def request_data(self):
        host = self.headers.get("Host","")
        if host not in {f"{n}:{self.server.server_port}" for n in ("127.0.0.1","localhost")}:
            raise ValueError("Use the loopback editor address.")
        if self.headers.get("Origin","http://"+host)!="http://"+host:
            raise ValueError("Editor requests must come from its local page.")
        size = int(self.headers.get("Content-Length",0))
        if not 0<size<=65536 or self.headers.get_content_type()!="application/json":
            raise ValueError("Invalid editor request.")
        return json.loads(self.rfile.read(size))

    def do_POST(self):
        try:
            data = self.request_data()
            with LOCK:
                kind,body = operation(self.path,data)
            self.send_bytes(200,kind,body)
        except (ValueError,TypeError,KeyError,FileNotFoundError) as exc:
            self.send_bytes(422,"text/plain",str(exc).encode())
        except Exception:
            import traceback
            traceback.print_exc()
            self.send_bytes(500,"text/plain",b"Geometry computation failed. See the editor service log.")


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--port",type=int,default=63372)
    port = cli.parse_args().port
    ThreadingHTTPServer(("127.0.0.1",port),Editor).serve_forever()
