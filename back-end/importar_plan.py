"""
importar_plan.py: importa (o solo valida) un plan de estudios desde un CSV.

Uso, desde back-end/:
    python importar_plan.py ARCHIVO.csv --carrera LCC \
        [--nombre "Licenciatura en Ciencias de la Computación" --plan "TO 2024"] \
        [--modo crear|actualizar] [--validar] [--base RUTA]

- `--modo` por defecto `crear` (la carrera no tiene que existir; `--nombre` y
  `--plan` son obligatorios: si falta alguno, o queda vacío, es uso incorrecto y
  sale con 2 antes de abrir el archivo). `actualizar` exige que exista y solo toca las
  materias: actualiza su nombre y cuatrimestre, reemplaza correlativas,
  requisitos y globales, y nunca borra materias ni progreso. El nombre y el plan
  de la carrera quedan como estaban: `--nombre`/`--plan` se pueden omitir y, si
  vienen, no se usan.
- `--validar` solo imprime el informe: no escribe nada.
- `--base` apunta a otra base (por defecto MAPA_DB_PATH o database/mapa.db).

Salida: errores (uno por línea), avisos y resumen. Código de salida: 0 importado
(o válido con --validar), 1 el archivo o la carrera tienen errores, 2 uso
incorrecto. Formato del CSV: docs/plantilla-plan.md.
"""

import argparse
import sqlite3
import sys
from contextlib import closing
from pathlib import Path

import importador
import models
import reglas
from config import Config
from db import conectar


class _Parser(argparse.ArgumentParser):
    """argparse que sale con código 2 y mensaje en español."""

    def error(self, message):
        # La línea de uso va entera en una sola línea (sin cortar por el ancho de la
        # terminal), así stderr queda en dos líneas: uso y «Error de uso: …» (D21).
        formato = argparse.HelpFormatter(self.prog, width=10_000)
        formato.add_usage(self.usage, self._actions, self._mutually_exclusive_groups)
        sys.stderr.write(formato.format_help())
        print(f"Error de uso: {message}", file=sys.stderr)
        sys.exit(2)


def _imprimir_resumen(r: importador.Resumen, modo: str) -> None:
    c = reglas.cantidad
    print(
        f"Resumen: {c(r.materias, 'materia', 'materias')}, "
        f"{c(r.correlativas, 'correlativa', 'correlativas')}, "
        f"{c(r.requisitos, 'requisito', 'requisitos')}, "
        f"{c(r.globales, 'requisito global', 'requisitos globales')}."
    )
    if modo == "actualizar":
        print(
            f"  Nuevas: {r.nuevas}. Actualizadas: {r.actualizadas}. Sin cambios: {r.sin_cambios}. "
            f"En la base y no en el archivo: {len(r.sobrantes)}. "
            f"Usuarios con inconsistencias: {r.usuarios_con_inconsistencias}."
        )


def _imprimir(errores, avisos) -> None:
    for e in errores:
        print(e)
    for a in avisos:
        print(f"Aviso: {a}")


def main(argv=None) -> int:
    """Punto de entrada del comando. Devuelve 0 (ok), 1 (errores del archivo) o 2 (uso o base)."""
    p = _Parser(prog="importar_plan.py", description="Importa un plan de estudios desde un CSV.")
    p.add_argument("archivo", type=Path)
    p.add_argument("--carrera", required=True, help="código de la carrera (p. ej. LCC)")
    p.add_argument("--nombre", help="nombre de la carrera (obligatorio con --modo crear)")
    p.add_argument("--plan", help="plan, p. ej. TO 2024 (obligatorio con --modo crear)")
    p.add_argument("--modo", choices=importador.MODOS, default="crear")
    p.add_argument("--validar", action="store_true", help="solo validar, sin escribir")
    p.add_argument("--base", type=Path, default=Config.DB_PATH, help="ruta de la base")
    args = p.parse_args(argv)
    # D21: en crear, nombre y plan son argumentos obligatorios; se chequea antes
    # de tocar el archivo o la base (sale con 2 y no escribe nada en stdout).
    if args.modo == "crear" and not ((args.nombre or "").strip() and (args.plan or "").strip()):
        p.error("Con --modo crear hacen falta --nombre y --plan.")

    if not args.archivo.is_file():
        print(f"Error de uso: no existe el archivo {args.archivo}.", file=sys.stderr)
        return 2
    if not args.base.is_file():
        print(f"Error de uso: no existe la base {args.base}.", file=sys.stderr)
        return 2
    contenido = args.archivo.read_bytes()
    datos = importador.DatosCarrera(args.carrera, args.nombre, args.plan)
    with closing(conectar(args.base)) as con:
        version = con.execute("PRAGMA user_version").fetchone()[0]
    if version < 2:
        print(
            f"La base está en la versión {version} del esquema; migrala antes con "
            "`python migrar.py`.",
            file=sys.stderr,
        )
        return 2

    if args.validar:
        with closing(conectar(args.base)) as con:
            informe = importador.validar(
                contenido, datos, args.modo, models.estado_base(con, args.carrera)
            )
        _imprimir(informe.errores, informe.avisos)
        if not informe.valido:
            print(f"El archivo tiene {reglas.cantidad(len(informe.errores), 'error', 'errores')}.")
            return 1
        _imprimir_resumen(informe.resumen, args.modo)
        print("El archivo es válido (no se escribió nada).")
        return 0

    try:
        resultado = models.importar_plan(args.base, contenido, datos, args.modo)
    except models.ErrorCarrera as e:
        print(e)
        return 1
    except models.ErrorImportacion as e:
        _imprimir(e.informe.errores, e.informe.avisos)
        print(e)
        return 1
    except (sqlite3.Error, RuntimeError) as e:
        print(f"No se importó nada: {e}", file=sys.stderr)
        return 1
    _imprimir([], resultado.avisos)
    _imprimir_resumen(resultado.resumen, args.modo)
    print(f"Copia de seguridad: {resultado.respaldo}")
    print(f"Listo: carrera {args.carrera} importada.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
