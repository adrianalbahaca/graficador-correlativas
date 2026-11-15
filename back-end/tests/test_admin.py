"""admin.py y es_admin (CA-90)."""

import sqlite3
from contextlib import closing

import admin


def es_admin(ruta, email):
    with closing(sqlite3.connect(ruta)) as con:
        return con.execute("SELECT es_admin FROM usuario WHERE email = ?", (email,)).fetchone()[0]


def test_ca90_hacer_y_quitar_admin(app, ruta_base, capsys):
    # La fixture `app` ya migró la base: la migración deja es_admin = 0 en todos.
    with closing(sqlite3.connect(ruta_base)) as con:
        assert con.execute("SELECT COUNT(*), SUM(es_admin) FROM usuario").fetchone() == (2, 0)
    assert admin.main(["hacer-admin", " PRUEBA1@ejemplo.com ", "--base", str(ruta_base)]) == 0
    assert es_admin(ruta_base, "prueba1@ejemplo.com") == 1
    assert es_admin(ruta_base, "prueba2@ejemplo.com") == 0
    assert admin.main(["quitar-admin", "prueba1@ejemplo.com", "--base", str(ruta_base)]) == 0
    assert es_admin(ruta_base, "prueba1@ejemplo.com") == 0
    capsys.readouterr()
    assert admin.main(["hacer-admin", "nadie@ejemplo.com", "--base", str(ruta_base)]) == 1
    assert capsys.readouterr().out.strip() == "No hay una cuenta con ese email."


def test_ca90_la_api_no_expone_es_admin(app, ruta_base, cliente):
    admin.main(["hacer-admin", "prueba1@ejemplo.com", "--base", str(ruta_base)])
    respuestas = [
        cliente.post(
            "/api/auth/ingresar",
            json={"email": "prueba1@ejemplo.com", "contrasena": "contrasena-de-prueba"},
        ),
        cliente.get("/api/auth/yo"),
        cliente.post(
            "/api/auth/registro",
            json={"email": "nuevo@ejemplo.com", "contrasena": "otra-contrasena"},
        ),
    ]
    for r in respuestas:
        assert r.status_code in (200, 201)
        assert "es_admin" not in r.get_data(as_text=True)
