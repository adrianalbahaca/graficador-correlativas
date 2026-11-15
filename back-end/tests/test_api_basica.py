"""Pruebas de humo de la API: lo que ya funcionaba antes de v4 tiene que seguir andando."""


def test_carreras(cliente):
    r = cliente.get("/api/carreras/")
    assert r.status_code == 200
    assert [c["codigo"] for c in r.get_json()] == ["LCC"]


def test_materias_lcc(cliente):
    r = cliente.get("/api/materias/?carrera=LCC")
    assert r.status_code == 200
    materias = r.get_json()
    assert len(materias) == 31
    r421 = next(m for m in materias if m["codigo"] == "R-421")
    assert r421["correlativas"] == ["R-411"]
    assert r421["requisitosGlobales"][0]["codigoRequerido"] == "R-314"


def test_materias_carrera_inexistente(cliente):
    r = cliente.get("/api/materias/?carrera=XYZ")
    assert r.status_code == 404
    assert r.get_json() == {"error": "Esa carrera no existe."}


def test_registro_ingreso_y_salida(cliente):
    r = cliente.post(
        "/api/auth/registro", json={"email": "Nueva@Ejemplo.com ", "contrasena": "12345678"}
    )
    assert r.status_code == 201
    assert r.get_json()["usuario"]["email"] == "nueva@ejemplo.com"
    assert cliente.get("/api/auth/yo").status_code == 200
    cliente.post("/api/auth/salir", json={})
    assert cliente.get("/api/auth/yo").status_code == 401


def test_registro_email_repetido(cliente):
    r = cliente.post(
        "/api/auth/registro", json={"email": "prueba1@ejemplo.com", "contrasena": "12345678"}
    )
    assert r.status_code == 400
    assert r.get_json()["error"] == "Ya hay una cuenta con ese email."


def test_ingreso_incorrecto(cliente):
    r = cliente.post(
        "/api/auth/ingresar", json={"email": "prueba1@ejemplo.com", "contrasena": "mala-mala"}
    )
    assert r.status_code == 401
    assert r.get_json()["error"] == "El email o la contraseña no coinciden."


def test_progreso_requiere_sesion(cliente):
    assert cliente.get("/api/progreso/?carrera=LCC").status_code == 401


def test_progreso_get(cliente_logueado):
    r = cliente_logueado.get("/api/progreso/?carrera=LCC")
    assert r.status_code == 200
    datos = r.get_json()
    assert datos["materias"]["R-111"] == {"estado": "aprobada", "nota": 8}
    assert len(datos["materias"]) == 5


def test_progreso_put_valido(cliente_logueado):
    r = cliente_logueado.put(
        "/api/progreso/?carrera=LCC",
        json={"cambios": [{"codigo": "R-121", "estado": "regular", "nota": None}]},
    )
    assert r.status_code == 200
    assert r.get_json()["materias"]["R-121"] == {"estado": "regular", "nota": None}


def test_progreso_put_formato_invalido(cliente_logueado):
    r = cliente_logueado.put(
        "/api/progreso/?carrera=LCC",
        json={"cambios": [{"codigo": "R-111", "estado": "regular", "nota": 7}]},
    )
    assert r.status_code == 400
    assert r.get_json()["error"] == "R-111: solo una materia aprobada lleva nota."
