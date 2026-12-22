"""Entrada serverless para Vercel: reutiliza el manejador de app.py.
Ojo: en Vercel el disco es temporal, así que la BD SQLite vive en /tmp
y se reinicia entre despliegues; para datos permanentes usa Render/Railway."""
import os, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
os.environ.setdefault("FOCALIA_DB", "/tmp/focalia.db")
import app
app.DB = Path("/tmp/focalia.db")
handler = app.H
