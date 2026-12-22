# 📸 Focalia Photo Manager

Aplicación web para gestionar una colección de fotografía, construida con **Python** (solo biblioteca estándar) y **SQLite**, con front-end en **HTML/CSS/JavaScript** sin frameworks.

## Qué hace
- CRUD completo de fotos (crear, listar, buscar, filtrar por serie y borrar) sobre una base de datos SQLite real.
- API REST JSON: `GET/POST /api/fotos`, `DELETE /api/fotos/<id>` y `GET /api/stats` (totales, favoritas y fotos por serie con `GROUP BY`).
- Datos de ejemplo que se crean solos la primera vez.
- Tests automáticos del flujo completo.

## Inicio de sesión
Solo quien inicia sesión puede añadir o borrar fotos; los demás solo ven la galería.
Usuario inicial: `ian` / `cambiame` (cámbialo con las variables de entorno `FOCALIA_USUARIO` y `FOCALIA_CLAVE` antes del primer arranque). Las contraseñas se guardan con hash SHA-256 y la sesión viaja en una cookie HttpOnly.

## Cómo ejecutarlo
```bash
python3 app.py
# abre http://localhost:8000
python3 -m pytest tests/   # o: python3 -c "import tests.test_app as t; t.test_crud_y_stats()"
```

## Para el currículum
> Desarrollé Focalia Photo Manager, una aplicación web full-stack con Python y SQLite: API REST con búsqueda y filtros, estadísticas agregadas en SQL, front-end responsive sin dependencias y tests automatizados. Sin librerías externas: solo la biblioteca estándar de Python.

## Ideas para seguir
- Subida de imágenes y miniaturas · Autenticación · Despliegue en Vercel/Railway · Migrar el front a React + Vite consumiendo la misma API.
