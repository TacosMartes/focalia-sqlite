"""Focalia Photo Manager — Python (stdlib) + SQLite.

API REST + front-end estático, sin dependencias externas.
Ejecutar:  python3 app.py   ->  http://localhost:8000
"""
import hashlib, hmac, json, os, secrets, sqlite3
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse, parse_qs

BASE = Path(__file__).parent
DB = BASE / "focalia.db"

def db():
    con = sqlite3.connect(DB); con.row_factory = sqlite3.Row
    con.execute("""CREATE TABLE IF NOT EXISTS usuarios(
        id INTEGER PRIMARY KEY AUTOINCREMENT, usuario TEXT UNIQUE NOT NULL, clave_hash TEXT NOT NULL)""")
    con.execute("""CREATE TABLE IF NOT EXISTS sesiones(
        token TEXT PRIMARY KEY, usuario TEXT NOT NULL)""")
    # Usuario inicial: se crea con las variables FOCALIA_USUARIO / FOCALIA_CLAVE
    u, c = os.environ.get("FOCALIA_USUARIO","ian"), os.environ.get("FOCALIA_CLAVE","cambiame")
    con.execute("INSERT OR IGNORE INTO usuarios(usuario,clave_hash) VALUES(?,?)",
                (u, hashlib.sha256(c.encode()).hexdigest())); con.commit()
    con.execute("""CREATE TABLE IF NOT EXISTS fotos(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        titulo TEXT NOT NULL, serie TEXT NOT NULL,
        lugar TEXT DEFAULT '', descripcion TEXT DEFAULT '',
        favorita INTEGER DEFAULT 0, imagen TEXT DEFAULT '', me_gusta INTEGER DEFAULT 0, creada TEXT DEFAULT CURRENT_TIMESTAMP)""")
    if con.execute("SELECT COUNT(*) FROM fotos").fetchone()[0] == 0:
        con.executemany("INSERT INTO fotos(titulo,serie,lugar,descripcion,favorita) VALUES(?,?,?,?,?)", [
            ("La ola contra la roca","Mar","Santa Cristina","Espuma blanca contra las rocas oscuras",1),
            ("Ría en calma","Mar","Ría do Burgo","Reflejos al atardecer",0),
            ("Cielo con pájaros","Cielo","Perillo","Hora azul",0),
            ("Margarita","Detalles","Santa Cristina","Primer plano de una flor",1),
            ("Calle nocturna","Ciudad y noche","A Coruña","Luces de la ciudad",0),
        ]); con.commit()
    return con

def usuario_actual(handler):
    cookie = handler.headers.get("Cookie","")
    token = next((p.split("=",1)[1] for p in cookie.split("; ") if p.startswith("sesion=")), None)
    if not token: return None
    with db() as con:
        r = con.execute("SELECT usuario FROM sesiones WHERE token=?", (token,)).fetchone()
        return r["usuario"] if r else None

class H(BaseHTTPRequestHandler):
    def _json(self, data, code=200):
        body = json.dumps(data, ensure_ascii=False).encode()
        self.send_response(code); self.send_header("Content-Type","application/json; charset=utf-8")
        self.send_header("Content-Length",str(len(body))); self.end_headers(); self.wfile.write(body)
    def do_GET(self):
        u = urlparse(self.path); q = parse_qs(u.query)
        if u.path == "/api/fotos":
            sql, args = "SELECT * FROM fotos WHERE 1=1", []
            if q.get("serie"): sql += " AND serie=?"; args.append(q["serie"][0])
            if q.get("q"): sql += " AND (titulo LIKE ? OR lugar LIKE ?)"; args += [f"%{q['q'][0]}%"]*2
            sql += " ORDER BY favorita DESC, id DESC"
            with db() as con: return self._json([dict(r) for r in con.execute(sql,args)])
        if u.path == "/api/stats":
            with db() as con:
                return self._json({"total":con.execute("SELECT COUNT(*) FROM fotos").fetchone()[0],
                    "favoritas":con.execute("SELECT COUNT(*) FROM fotos WHERE favorita=1").fetchone()[0],
                    "por_serie":[dict(r) for r in con.execute("SELECT serie,COUNT(*) n FROM fotos GROUP BY serie ORDER BY n DESC")]})
        f = BASE/"static"/("index.html" if u.path=="/" else u.path.lstrip("/"))
        if f.is_file() and BASE/"static" in f.resolve().parents:
            data=f.read_bytes(); self.send_response(200)
            self.send_header("Content-Type","text/html; charset=utf-8" if f.suffix==".html" else "text/plain")
            self.send_header("Content-Length",str(len(data))); self.end_headers(); return self.wfile.write(data)
        self._json({"error":"no encontrado"},404)
    def do_POST(self):
        ruta = urlparse(self.path).path
        if ruta == "/api/login":
            d=json.loads(self.rfile.read(int(self.headers.get("Content-Length",0))) or b"{}")
            with db() as con:
                r=con.execute("SELECT clave_hash FROM usuarios WHERE usuario=?",(d.get("usuario",""),)).fetchone()
                if not r or not hmac.compare_digest(r["clave_hash"], hashlib.sha256(str(d.get("clave","")).encode()).hexdigest()):
                    return self._json({"error":"usuario o clave incorrectos"},401)
                token=secrets.token_hex(24)
                con.execute("INSERT INTO sesiones(token,usuario) VALUES(?,?)",(token,d["usuario"])); con.commit()
            body=json.dumps({"usuario":d["usuario"]}).encode()
            self.send_response(200); self.send_header("Content-Type","application/json")
            self.send_header("Set-Cookie",f"sesion={token}; HttpOnly; Path=/; SameSite=Lax")
            self.send_header("Content-Length",str(len(body))); self.end_headers(); return self.wfile.write(body)
        if ruta == "/api/logout":
            return self._json({"ok":True})
        if ruta != "/api/fotos": return self._json({"error":"no encontrado"},404)
        d=json.loads(self.rfile.read(int(self.headers.get("Content-Length",0))) or b"{}")
        if not d.get("titulo") or not d.get("serie"): return self._json({"error":"titulo y serie son obligatorios"},400)
        with db() as con:
            cur=con.execute("INSERT INTO fotos(titulo,serie,lugar,descripcion,favorita,imagen) VALUES(?,?,?,?,?,?)",
                (d["titulo"],d["serie"],d.get("lugar",""),d.get("descripcion",""),1 if d.get("favorita") else 0,d.get("imagen",""))); con.commit()
            return self._json(dict(con.execute("SELECT * FROM fotos WHERE id=?",(cur.lastrowid,)).fetchone()),201)
    def do_PATCH(self):
        parts=urlparse(self.path).path.strip("/").split("/")
        if len(parts)==4 and parts[:2]==["api","fotos"] and parts[3]=="megusta" and parts[2].isdigit():
            with db() as con:
                con.execute("UPDATE fotos SET me_gusta=me_gusta+1 WHERE id=?",(int(parts[2]),)); con.commit()
                r=con.execute("SELECT me_gusta FROM fotos WHERE id=?",(int(parts[2]),)).fetchone()
                return self._json({"me_gusta":r["me_gusta"] if r else 0})
        self._json({"error":"no encontrado"},404)
    def do_DELETE(self):
        parts=urlparse(self.path).path.strip("/").split("/")
        if len(parts)==3 and parts[:2]==["api","fotos"] and parts[2].isdigit():
            if not usuario_actual(self): return self._json({"error":"inicia sesión para borrar fotos"},401)
            with db() as con:
                cur=con.execute("DELETE FROM fotos WHERE id=?",(int(parts[2]),)); con.commit()
                return self._json({"borrada":cur.rowcount>0})
        self._json({"error":"no encontrado"},404)
    def log_message(self,*a): pass

if __name__ == "__main__":
    db().close(); print("Focalia Photo Manager en http://localhost:8000")
    ThreadingHTTPServer(("127.0.0.1",8000),H).serve_forever()
