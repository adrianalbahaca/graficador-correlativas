"""
Genera front-end/verificacion/datos/casos-diferenciales.json: planes y progresos al azar
(semilla fija) con los resultados de reglas.py, para que el Verificador compare el espejo
del front (reglas.ts) contra el back en muchos más casos que los compartidos (CA-17).

Uso, desde back-end/:  uv run python tests/verificacion/generar_casos_diferenciales.py
"""

import json
import random
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parents[1]))

import reglas as r  # noqa: E402

SALIDA = AQUI.parents[2] / "front-end" / "verificacion" / "datos" / "casos-diferenciales.json"
LETRAS = ["A", "B", "a", "R-", "R-1", "Z.", "m_"]


def plan_al_azar(rnd: random.Random) -> r.Plan:
    n = rnd.randint(1, 22)
    codigos = sorted({f"{rnd.choice(LETRAS)}{rnd.randint(0, 40)}" for _ in range(n)})
    rnd.shuffle(codigos)
    materias = {
        c: r.Materia(
            c, f"Materia {c}", rnd.choice([None, *range(1, 11)]) if rnd.random() < 0.9 else None
        )
        for c in codigos
    }
    correlativas = {}
    for i, c in enumerate(codigos):
        previas = codigos[:i]
        if previas and rnd.random() < 0.7:
            correlativas[c] = rnd.sample(previas, rnd.randint(1, min(3, len(previas))))
    requisito = {}
    for c in codigos:
        x = rnd.random()
        if x < 0.12:
            requisito[c] = r.Requisito(
                "todas_hasta_cuatrimestre", rnd.randint(1, 10), rnd.choice(["regular", "aprobada"])
            )
        elif x < 0.2:
            requisito[c] = r.Requisito("todas_restantes", None, rnd.choice(["regular", "aprobada"]))
    globales = []
    for _ in range(rnd.randint(0, 2)):
        desde = rnd.randint(1, 10)
        globales.append(
            r.RequisitoGlobal(
                rnd.choice(codigos),
                desde,
                rnd.choice([None, rnd.randint(desde, 10)]),
                rnd.choice(["regular", "aprobada"]),
                "Requiere algo",
            )
        )
    return r.Plan(None, materias, correlativas, requisito, globales)


def main() -> None:
    rnd = random.Random(2026)
    casos = []
    for i in range(300):
        plan = plan_al_azar(rnd)
        codigos = sorted(plan.materias)
        progreso = {c: rnd.choice(["regular", "aprobada"]) for c in codigos if rnd.random() < 0.55}
        cambios = [
            r.Cambio(c, rnd.choice(["pendiente", "regular", "aprobada"]), None)
            for c in rnd.sample(codigos, rnd.randint(1, min(4, len(codigos))))
        ]
        vp = r.previsualizar(plan, progreso, cambios)
        casos.append(
            {
                "nombre": f"azar {i}",
                "materias": r.a_json(plan),
                "progreso": progreso,
                "cambios": [
                    {"codigo": c.codigo, "estado": c.estado, "nota": None} for c in cambios
                ],
                "esperado": {
                    "faltantes": {
                        c: [f.a_json() for f in r.faltantes(plan, progreso, c)] for c in codigos
                    },
                    "estadosVisuales": {c: r.estado_visual(plan, progreso, c) for c in codigos},
                    "requeridas": {c: r.requeridas_por(plan, c) for c in codigos},
                    "dependientes": {c: sorted(r.dependientes_de(plan, c)) for c in codigos},
                    "inconsistencias": [e.a_json() for e in r.inconsistencias(plan, progreso)],
                    "vistaPrevia": {
                        "estadoFinal": vp.estado_final,
                        "afectadas": [a.a_json() for a in vp.afectadas],
                        "errores": [e.a_json() for e in vp.errores],
                    },
                },
            }
        )
    SALIDA.write_text(json.dumps({"casos": casos}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(casos)} casos en {SALIDA}")


if __name__ == "__main__":
    main()
