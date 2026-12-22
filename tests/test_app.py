import json, sys, tempfile, threading, urllib.request
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
import app
from http.server import ThreadingHTTPServer

def test_crud_y_stats(tmp_path=None):
    app.DB = Path(tempfile.mkdtemp()) / "test.db"
    srv = ThreadingHTTPServer(("127.0.0.1", 0), app.H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    fotos = json.load(urllib.request.urlopen(base + "/api/fotos"))
    assert len(fotos) == 5
    # sin sesión no se puede añadir
    try:
        urllib.request.urlopen(urllib.request.Request(base + "/api/fotos", method="POST",
            data=b'{"titulo":"X","serie":"Mar"}', headers={"Content-Type":"application/json"}))
        raise AssertionError("debería pedir sesión")
    except urllib.error.HTTPError as e:
        assert e.code == 401
    login = urllib.request.urlopen(urllib.request.Request(base + "/api/login", method="POST",
        data=json.dumps({"usuario":"ian","clave":"cambiame"}).encode(),
        headers={"Content-Type":"application/json"}))
    cookie = login.headers["Set-Cookie"].split(";")[0]
    req = urllib.request.Request(base + "/api/fotos", method="POST",
        data=json.dumps({"titulo":"Nueva","serie":"Mar","favorita":True}).encode(),
        headers={"Content-Type":"application/json","Cookie":cookie})
    nueva = json.load(urllib.request.urlopen(req)); assert nueva["titulo"] == "Nueva"
    stats = json.load(urllib.request.urlopen(base + "/api/stats")); assert stats["total"] == 6
    req = urllib.request.Request(f"{base}/api/fotos/{nueva['id']}", method="DELETE", headers={"Cookie":cookie})
    assert json.load(urllib.request.urlopen(req))["borrada"] is True
    srv.shutdown()
