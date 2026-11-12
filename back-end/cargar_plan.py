"""
cargar_plan.py: carga (o actualiza) el plan de estudios en la base de datos.

Uso, desde la carpeta del backend (la misma donde está app.py):
    python cargar_plan.py plan.csv
    python cargar_plan.py plan.csv requisitos_globales.csv

Formato del CSV del plan (la primera fila son los encabezados):

    codigo,nombre,correlativas,cuatrimestre,requisito_tipo,requisito_parametro,requisito_estado
    R-111,Álgebra y Geometría Analítica I,,1,,,
    R-123,Programación II,R-113,2,,,
    R-512,Práctica Profesional,,9,todas_hasta_cuatrimestre,7,regular
    R-521,Tesina,,10,todas_restantes,,aprobada

- Una fila por materia.
- En `correlativas` van los códigos separados por espacios (o por ; si el archivo
  separa las columnas con coma). Si no tiene correlativas, se deja vacío.
- `cuatrimestre` es opcional, pero es necesario para resolver el requisito
  `todas_hasta_cuatrimestre`. Va de 1 a 10.
- `requisito_tipo` es opcional. Puede ser:
    * `todas_hasta_cuatrimestre`: todas las materias con cuatrimestre <= parámetro.
    * `todas_restantes`: todas las demás materias de la base.
- `requisito_parametro` es el cuatrimestre límite (por ejemplo, 7).
- `requisito_estado` puede ser `regular` (regular o aprobada) o `aprobada`.
  Si se omite, se usa `regular`.
- Las columnas pueden separarse con coma, punto y coma o tabulador: se detecta solo.
- Los nombres con comas tienen que ir entre comillas ("Análisis I, parte A"). Si
  exportás desde una planilla, ya lo hace sola.

Formato del CSV de requisitos globales (opcional):

    codigo_requerido,desde_cuatrimestre,hasta_cuatrimestre,estado_minimo,descripcion
    R-314,7,,aprobada,Requiere: Inglés aprobado

- `codigo_requerido`: materia que debe cumplir el requisito.
- `desde_cuatrimestre`: desde qué cuatrimestre se aplica (1 a 10).
- `hasta_cuatrimestre`: hasta qué cuatrimestre se aplica (opcional; vacío = sin límite).
- `estado_minimo`: `regular` o `aprobada`.
- `descripcion`: texto que se muestra en el nodo.
- Si no pasás el segundo archivo, los requisitos globales existentes no se tocan.

Qué hace:
- Valida todo el archivo ANTES de tocar la base. Si hay un error, no carga nada y
  te dice qué línea corregir.
- Si una materia ya existe, le actualiza el nombre y el cuatrimestre, y reemplaza
  sus correlativas y su requisito especial.
- Si pasás el CSV de requisitos globales, reemplaza todos los requisitos globales.
- No borra materias que estén en la base y no estén en el archivo. Esto es a
  propósito: cuando existan los usuarios con su progreso, borrar una materia
  también borraría ese progreso (ON DELETE CASCADE).
- Carga todo en una sola transacción: o entra todo, o no entra nada.
"""

import csv
import re
import sqlite3
import sys
from contextlib import closing
from pathlib import Path

from config import Config
from db import asignar_carrera_defecto, migrar

DB_PATH = Config.DB_PATH

# Tipos de requisito que entiende el frontend. Si agregás uno nuevo, actualizá
# también `Requisito` en front-end/src/types/Materia.ts y `esCursable` en front-end/src/mapa/estados.ts.
TIPOS_REQUISITO = {"todas_hasta_cuatrimestre", "todas_restantes"}
ESTADOS_MINIMOS = {"regular", "aprobada"}


def detectar_separador(texto: str) -> str:
    """Elige el separador de columnas que más aparece en la primera fila."""
    primera = texto.splitlines()[0]
    return max(",;\t", key=primera.count)


def leer_plan(ruta: Path):
    """Lee el CSV y devuelve (materias, correlativas, requisitos, errores)."""
    texto = ruta.read_text(encoding="utf-8-sig")  # utf-8-sig tolera el BOM de las planillas
    if not texto.strip():
        return {}, {}, {}, ["el archivo está vacío"]

    lector = csv.DictReader(texto.splitlines(), delimiter=detectar_separador(texto))
    campos = [c.strip().lower() for c in (lector.fieldnames or [])]
    faltan = {"codigo", "nombre", "correlativas"} - set(campos)
    if faltan:
        return {}, {}, {}, [f"faltan columnas en el encabezado: {', '.join(sorted(faltan))}"]
    lector.fieldnames = campos

    # codigo -> {"nombre": str, "cuatrimestre": int | None}
    materias = {}
    correlativas = {}  # codigo -> lista de códigos
    # codigo -> {"tipo": str, "parametro": int | None, "estado_minimo": str}
    requisitos = {}
    errores = []

    for n, fila in enumerate(lector, start=2):  # la línea 1 es el encabezado
        codigo = (fila.get("codigo") or "").strip()
        nombre = (fila.get("nombre") or "").strip()
        crudo = fila.get("correlativas") or ""

        if not codigo and not nombre:
            continue  # línea vacía
        if not codigo or not nombre:
            errores.append(f"línea {n}: falta el código o el nombre")
            continue
        if codigo in materias:
            errores.append(f"línea {n}: el código {codigo} está repetido")
            continue

        # Cuatrimestre opcional. Se usa para los requisitos "hasta X cuatrimestre".
        cuatrimestre_crudo = (fila.get("cuatrimestre") or "").strip()
        cuatrimestre = None
        if cuatrimestre_crudo:
            try:
                cuatrimestre = int(cuatrimestre_crudo)
            except ValueError:
                errores.append(f"línea {n}: el cuatrimestre debe ser un número")
                continue
            if not 1 <= cuatrimestre <= 10:
                errores.append(f"línea {n}: el cuatrimestre debe estar entre 1 y 10")
                continue

        materias[codigo] = {"nombre": nombre, "cuatrimestre": cuatrimestre}

        lista = [c for c in re.split(r"[\s;,]+", crudo.strip()) if c]
        correlativas[codigo] = list(dict.fromkeys(lista))  # sin repetidos, en el mismo orden

        # Requisito especial opcional (Opción 2). No reemplaza a las correlativas:
        # se guarda aparte y el frontend lo evalúa después de las correlativas.
        tipo = (fila.get("requisito_tipo") or "").strip().lower()
        if tipo:
            parametro_crudo = (fila.get("requisito_parametro") or "").strip()
            estado = (fila.get("requisito_estado") or "").strip().lower() or "regular"

            if tipo not in TIPOS_REQUISITO:
                errores.append(
                    f"línea {n}: requisito_tipo desconocido '{tipo}' "
                    f"(usá {', '.join(sorted(TIPOS_REQUISITO))})"
                )
                continue
            if estado not in ESTADOS_MINIMOS:
                errores.append(
                    f"línea {n}: requisito_estado debe ser "
                    f"{' o '.join(sorted(ESTADOS_MINIMOS))}"
                )
                continue

            parametro = None
            if tipo == "todas_hasta_cuatrimestre":
                if not parametro_crudo:
                    errores.append(
                        f"línea {n}: falta requisito_parametro para "
                        "'todas_hasta_cuatrimestre'"
                    )
                    continue
                try:
                    parametro = int(parametro_crudo)
                except ValueError:
                    errores.append(
                        f"línea {n}: requisito_parametro debe ser un número"
                    )
                    continue
                if not 1 <= parametro <= 10:
                    errores.append(
                        f"línea {n}: requisito_parametro debe estar entre 1 y 10"
                    )
                    continue

            requisitos[codigo] = {
                "tipo": tipo,
                "parametro": parametro,
                "estado_minimo": estado,
            }

    for codigo, lista in correlativas.items():
        for c in lista:
            if c == codigo:
                errores.append(f"{codigo}: no puede ser correlativa de sí misma")
            elif c not in materias:
                errores.append(f"{codigo}: la correlativa {c} no existe en el plan")

    return materias, correlativas, requisitos, errores


def leer_requisitos_globales(ruta: Path, materias):
    """Lee el CSV de requisitos globales y devuelve (lista, errores).

    Un requisito global se aplica a todas las materias cuyo cuatrimestre esté
    dentro de [desde_cuatrimestre, hasta_cuatrimestre]. Si `hasta` es None,
    no hay límite superior. Ejemplo: desde 4.º año, Inglés aprobado.
    """
    texto = ruta.read_text(encoding="utf-8-sig")
    if not texto.strip():
        return [], ["el archivo de requisitos globales está vacío"]

    lector = csv.DictReader(texto.splitlines(), delimiter=detectar_separador(texto))
    campos = [c.strip().lower() for c in (lector.fieldnames or [])]
    faltan = {
        "codigo_requerido",
        "desde_cuatrimestre",
        "estado_minimo",
        "descripcion",
    } - set(campos)
    if faltan:
        return [], [
            "faltan columnas en el encabezado de requisitos globales: "
            + ", ".join(sorted(faltan))
        ]
    lector.fieldnames = campos

    requisitos = []
    errores = []

    for n, fila in enumerate(lector, start=2):
        codigo = (fila.get("codigo_requerido") or "").strip()
        desde_crudo = (fila.get("desde_cuatrimestre") or "").strip()
        hasta_crudo = (fila.get("hasta_cuatrimestre") or "").strip()
        estado = (fila.get("estado_minimo") or "").strip().lower()
        descripcion = (fila.get("descripcion") or "").strip()

        if not codigo and not desde_crudo and not estado and not descripcion:
            continue  # línea vacía

        if not codigo or not desde_crudo or not estado or not descripcion:
            errores.append(f"línea {n}: faltan datos del requisito global")
            continue
        if codigo not in materias:
            errores.append(
                f"línea {n}: la materia requerida {codigo} no existe en el plan"
            )
            continue

        try:
            desde = int(desde_crudo)
        except ValueError:
            errores.append(f"línea {n}: desde_cuatrimestre debe ser un número")
            continue
        if not 1 <= desde <= 10:
            errores.append(
                f"línea {n}: desde_cuatrimestre debe estar entre 1 y 10"
            )
            continue

        hasta = None
        if hasta_crudo:
            try:
                hasta = int(hasta_crudo)
            except ValueError:
                errores.append(
                    f"línea {n}: hasta_cuatrimestre debe ser un número"
                )
                continue
            if not 1 <= hasta <= 10:
                errores.append(
                    f"línea {n}: hasta_cuatrimestre debe estar entre 1 y 10"
                )
                continue
            if hasta < desde:
                errores.append(
                    f"línea {n}: hasta_cuatrimestre no puede ser menor que "
                    "desde_cuatrimestre"
                )
                continue

        if estado not in ESTADOS_MINIMOS:
            errores.append(
                f"línea {n}: estado_minimo debe ser "
                f"{' o '.join(sorted(ESTADOS_MINIMOS))}"
            )
            continue

        # Evitamos que una materia se exija a sí misma. Si la materia requerida
        # cae dentro del rango, el requisito sería imposible de cumplir.
        cuatrimestre_requerido = materias[codigo]["cuatrimestre"]
        if cuatrimestre_requerido is not None:
            hasta_efectivo = hasta if hasta is not None else 10
            if desde <= cuatrimestre_requerido <= hasta_efectivo:
                errores.append(
                    f"línea {n}: {codigo} está dentro del rango del requisito "
                    "y se exigiría a sí misma"
                )
                continue

        requisitos.append(
            {
                "codigo_requerido": codigo,
                "desde_cuatrimestre": desde,
                "hasta_cuatrimestre": hasta,
                "estado_minimo": estado,
                "descripcion": descripcion,
            }
        )

    return requisitos, errores


def buscar_ciclo(correlativas):
    """Devuelve una lista con un ciclo de correlativas (A -> B -> A), o None."""
    estado = {}  # 0 = en curso, 1 = terminado

    def visitar(codigo, camino):
        if estado.get(codigo) == 1:
            return None
        if estado.get(codigo) == 0:
            return camino + [codigo]
        estado[codigo] = 0
        for otra in correlativas.get(codigo, []):
            hallado = visitar(otra, camino + [codigo])
            if hallado:
                return hallado
        estado[codigo] = 1
        return None

    for codigo in correlativas:
        hallado = visitar(codigo, [])
        if hallado:
            return hallado[hallado.index(hallado[-1]):]
    return None


def cargar(materias, correlativas, requisitos, requisitos_globales=None):
    """Carga el plan y, si se pasó, reemplaza los requisitos globales.

    `requisitos_globales=None` significa "no se pasó el archivo": en ese caso
    no se tocan los requisitos globales existentes. Una lista vacía significa
    "se pasó un archivo sin filas": se borran todos.
    """
    with closing(sqlite3.connect(DB_PATH)) as con:
        con.execute("PRAGMA foreign_keys = ON")

        with con:  # una sola transacción: confirma al salir o deshace si hay un error
            for codigo, datos in materias.items():
                # `cuatrimestre` es nuevo (Opción 2): se actualiza junto al nombre.
                con.execute(
                    "INSERT INTO materia (codigo, nombre, cuatrimestre) VALUES (?, ?, ?) "
                    "ON CONFLICT(codigo) DO UPDATE SET "
                    "nombre = excluded.nombre, "
                    "cuatrimestre = excluded.cuatrimestre",
                    (codigo, datos["nombre"], datos["cuatrimestre"]),
                )
            # Las materias nuevas quedan en la carrera por defecto (hoy, LCC).
            asignar_carrera_defecto(con, Config.CARRERA_DEFECTO)
            for codigo, lista in correlativas.items():
                con.execute(
                    "DELETE FROM correlativas WHERE codigo_materia = ?", (codigo,)
                )
                con.executemany(
                    "INSERT INTO correlativas (codigo_materia, codigo_correlativa) "
                    "VALUES (?, ?)",
                    [(codigo, c) for c in lista],
                )

            # Reemplazamos el requisito de todas las materias que vienen en el CSV.
            # Así, si una materia dejó de tener requisito, se borra el anterior.
            for codigo in materias:
                con.execute("DELETE FROM requisito WHERE codigo_materia = ?", (codigo,))
            for codigo, req in requisitos.items():
                con.execute(
                    "INSERT INTO requisito "
                    "(codigo_materia, tipo, parametro, estado_minimo) "
                    "VALUES (?, ?, ?, ?)",
                    (codigo, req["tipo"], req["parametro"], req["estado_minimo"]),
                )

            # Opción A: los requisitos globales son de todo el plan, no de una
            # materia puntual. Si se pasó el archivo, reemplazamos todos.
            if requisitos_globales is not None:
                con.execute("DELETE FROM requisito_global")
                con.executemany(
                    "INSERT INTO requisito_global "
                    "(codigo_requerido, desde_cuatrimestre, hasta_cuatrimestre, "
                    "estado_minimo, descripcion) "
                    "VALUES (?, ?, ?, ?, ?)",
                    [
                        (
                            req["codigo_requerido"],
                            req["desde_cuatrimestre"],
                            req["hasta_cuatrimestre"],
                            req["estado_minimo"],
                            req["descripcion"],
                        )
                        for req in requisitos_globales
                    ],
                )

        total_materias = con.execute("SELECT COUNT(*) FROM materia").fetchone()[0]
        total_correlativas = con.execute("SELECT COUNT(*) FROM correlativas").fetchone()[0]
        total_requisitos = con.execute("SELECT COUNT(*) FROM requisito").fetchone()[0]
        total_globales = con.execute("SELECT COUNT(*) FROM requisito_global").fetchone()[0]
    return total_materias, total_correlativas, total_requisitos, total_globales


def verificar_esquema():
    """Avisa con un mensaje claro si la base es anterior a la Opción 2/A."""
    with sqlite3.connect(DB_PATH) as con:
        columnas_materia = {
            fila[1] for fila in con.execute("PRAGMA table_info(materia)")
        }
        tablas = {
            fila[0]
            for fila in con.execute("SELECT name FROM sqlite_master WHERE type='table'")
        }

    if (
        "cuatrimestre" not in columnas_materia
        or "requisito" not in tablas
        or "requisito_global" not in tablas
    ):
        sys.exit(
            "La base tiene un esquema viejo "
            "(sin cuatrimestre/requisito/requisito_global).\n"
            "Recreala desde back-end/ con:\n"
            "  rm database/mapa.db\n"
            "  sqlite3 database/mapa.db < database/esquema.sql\n"
            "Después volvé a ejecutar cargar_plan.py."
        )


def main():
    ruta = Path(sys.argv[1] if len(sys.argv) > 1 else "plan.csv")
    ruta_globales = Path(sys.argv[2]) if len(sys.argv) > 2 else None

    if not ruta.exists():
        sys.exit(f"No encuentro el archivo {ruta}")
    if ruta_globales is not None and not ruta_globales.exists():
        sys.exit(f"No encuentro el archivo de requisitos globales {ruta_globales}")
    if not DB_PATH.exists():
        sys.exit(f"No encuentro la base en {DB_PATH}. ¿Ya corriste el esquema?")

    # Primero llevamos la base al esquema actual (carreras, usuarios, progreso).
    # Es idempotente y no borra datos.
    migrar(DB_PATH, Config.CARRERA_DEFECTO)
    verificar_esquema()

    materias, correlativas, requisitos, errores = leer_plan(ruta)

    if not errores:
        ciclo = buscar_ciclo(correlativas)
        if ciclo:
            errores.append("hay un ciclo en las correlativas: " + " -> ".join(ciclo))

    # El archivo de requisitos globales es opcional. Si no se pasa, los
    # requisitos globales que ya estén en la base no se modifican.
    requisitos_globales = None
    if not errores and ruta_globales is not None:
        requisitos_globales, errores_globales = leer_requisitos_globales(
            ruta_globales, materias
        )
        errores.extend(errores_globales)

    if errores:
        print("No se cargó nada. Corregí esto en el archivo:")
        for error in errores:
            print(f"  - {error}")
        sys.exit(1)

    (
        total_materias,
        total_correlativas,
        total_requisitos,
        total_globales,
    ) = cargar(materias, correlativas, requisitos, requisitos_globales)
    print(f"Listo: {len(materias)} materias leídas del archivo.")
    print(
        f"La base ahora tiene {total_materias} materias, "
        f"{total_correlativas} correlativas, {total_requisitos} requisitos especiales "
        f"y {total_globales} requisitos globales."
    )
    if ruta_globales is None:
        print(
            "No se pasó archivo de requisitos globales: "
            "no se modificaron los existentes."
        )


if __name__ == "__main__":
    main()
