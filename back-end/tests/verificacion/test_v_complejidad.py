"""
Medición simple de la complejidad que prometen los TAD (docstrings de reglas.py,
importador.py, limite_login.py y docs/arquitectura.md). Los umbrales son holgados:
lo que se busca es detectar un crecimiento peor que el prometido, no medir la máquina.
"""

import sqlite3
import time

from apoyo_verificacion import plan_artificial

import importador as imp
import reglas as r
from limite_login import SQL_TABLA, IntentosLogin, Limites


def cronometrar(funcion, repeticiones=3):
    mejor = float("inf")
    for _ in range(repeticiones):
        t0 = time.perf_counter()
        funcion()
        mejor = min(mejor, time.perf_counter() - t0)
    return mejor


def test_plan_de_300_con_todas_restantes_se_arma_rapido():
    # Peor caso declarado: O(n²) al precalcular `requeridas` con n ≤ 300.
    t = cronometrar(lambda: plan_artificial(300, "restantes"))
    assert t < 1.0, t


def test_previsualizar_cascada_maxima_300_materias():
    plan = plan_artificial(300, "cadena")
    p = {c: "aprobada" for c in plan.materias}
    t = cronometrar(lambda: r.previsualizar(plan, p, [r.Cambio("M000", "pendiente")]), 1)
    # O(n²·r) declarado; 300 materias en cadena (299 vueltas) tiene que seguir siendo usable.
    assert t < 5.0, t


def test_faltantes_es_casi_constante_por_materia():
    plan = plan_artificial(300, "restantes")
    m = "M299"
    t = cronometrar(lambda: [r.faltantes(plan, {}, m) for _ in range(100)])
    assert t < 1.0, t  # r = 299 requeridas, O(r log r) por llamada


def test_dependientes_de_lineal():
    chico, grande = plan_artificial(150, "cadena"), plan_artificial(600, "cadena")
    t1 = cronometrar(lambda: r.dependientes_de(chico, "M000"), 5)
    t2 = cronometrar(lambda: r.dependientes_de(grande, "M000"), 5)
    assert t2 / max(t1, 1e-6) < 12, (t1, t2)  # 4× datos → ~4× tiempo (O(n + aristas))


def _csv_cadena(n, ciclo=False):
    filas = ["codigo,nombre,correlativas,cuatrimestre"]
    for i in range(n):
        prev = f"M{i - 1:03d}" if i else (f"M{n - 1:03d}" if ciclo else "")
        filas.append(f"M{i:03d},Materia {i},{prev},{1 + i % 10}")
    return "\n".join(filas) + "\n"


def test_importador_lineal_y_tarjan_sin_recursion():
    datos = imp.DatosCarrera("PRU", "P", "1")
    base = imp.EstadoBase(False)
    t1 = cronometrar(lambda: imp.validar(_csv_cadena(75), datos, "crear", base))
    t2 = cronometrar(lambda: imp.validar(_csv_cadena(300), datos, "crear", base))
    assert t2 / max(t1, 1e-6) < 16, (t1, t2)  # 4× datos; O(n + e)
    inf = imp.validar(_csv_cadena(300, ciclo=True), datos, "crear", base)
    assert len(inf.errores) == 1 and inf.errores[0].startswith(
        "Fila 2: hay un ciclo de correlativas: M000 → M299 → M298 → "
    )
    assert inf.errores[0].count("→") == 300


def test_intentos_login_usa_la_clave_primaria():
    con = sqlite3.connect(":memory:")
    con.execute(SQL_TABLA)
    plan = con.execute(
        "EXPLAIN QUERY PLAN SELECT fallos, inicio_ventana FROM intento_login "
        "WHERE tipo = ? AND valor = ?",
        ("email", "a"),
    ).fetchall()
    assert any("USING" in str(f) and ("PRIMARY KEY" in str(f) or "INDEX" in str(f)) for f in plan)
    intentos = IntentosLogin(con, Limites())
    con.executemany(
        "INSERT INTO intento_login VALUES ('ip', ?, 1, 0, NULL)",
        [(f"10.{i // 65536}.{i // 256 % 256}.{i % 256}",) for i in range(50_000)],
    )
    con.commit()
    t = cronometrar(lambda: [intentos.verificar("a@b.c", "10.0.0.1", 10) for _ in range(1000)])
    assert t < 1.0, t
