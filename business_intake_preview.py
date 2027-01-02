"""Local-only preview. No production emails or payment requests are initiated by this server."""
import argparse
import mimetypes
import secrets
from pathlib import Path
from wsgiref.simple_server import make_server
from business_intake import Store, create_intake_app, wrap_business_intake

ROOT=Path(__file__).resolve().parent/"frontend"

def create_preview(port,database):
    store=Store(database,secrets.token_hex(32))
    origin=f"http://127.0.0.1:{port}"
    intake=create_intake_app(store,[origin])
    def static(env,start):
        if env.get("REQUEST_METHOD")!="GET":
            start("405 Method Not Allowed",[("Content-Type","text/plain")]);return [b"Method not allowed"]
        path=env.get("PATH_INFO","/")
        if path=="/business-intake-config.js":
            body=b"window.STB_BUSINESS_INTAKE_ENDPOINT = '/api/business-enquiries';"
            kind="text/javascript"
        else:
            try:
                candidate=(ROOT/(path.lstrip("/") or "business.html")).resolve()
                if not candidate.is_relative_to(ROOT) or not candidate.is_file() or candidate.name.startswith("."):
                    raise FileNotFoundError
                body=candidate.read_bytes();kind=mimetypes.guess_type(candidate.name)[0] or "application/octet-stream"
            except (OSError,ValueError):
                start("404 Not Found",[("Content-Type","text/plain")]);return [b"Not found"]
        start("200 OK",[("Content-Type",kind),("Cache-Control","no-store"),("X-Robots-Tag","noindex"),
            ("Content-Security-Policy","default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; font-src 'self'; form-action 'self'; frame-ancestors 'none'")])
        return [body]
    return wrap_business_intake(static,intake)

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port",type=int,default=8765)
    parser.add_argument("--database",required=True,help="Local QA SQLite path outside the frontend directory")
    args=parser.parse_args()
    path=Path(args.database).resolve()
    if path.is_relative_to(ROOT):
        parser.error("Database must be outside the public frontend directory")
    if not 1024<=args.port<=65535:
        parser.error("Port must be between 1024 and 65535")
    application=create_preview(args.port,str(path))
    with make_server("127.0.0.1",args.port,application) as server:
        print(f"Local-only QA preview: http://127.0.0.1:{args.port}/business.html",flush=True)
        server.serve_forever()
