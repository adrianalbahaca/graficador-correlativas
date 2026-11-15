"""
limite_login.py: límite de intentos de ingreso por email y por IP (docs/tad.md §5).

Estructura de datos: la tabla `intento_login`, con clave primaria (tipo, valor).
Funciona como un diccionario persistente `Clave(tipo, valor) → (fallos,
inicio_ventana, bloqueado_hasta)`: cada operación lee o escribe a lo sumo dos
claves (la del email y la de la IP) por el índice de la clave primaria, así que
`verificar`, `registrar_fallo` y `registrar_exito` son O(log n) en la cantidad
de registros. `limpiar` recorre la tabla: O(n), pero la tabla queda chica
porque se poda en cada ingreso.

Se guarda en SQLite (y no en memoria) para que los contadores sobrevivan a un
reinicio del servidor. Todos los tiempos son segundos epoch UTC y se reciben
como parámetro `ahora` para poder probar sin esperar.
"""

import sqlite3
from dataclasses import dataclass

SQL_TABLA = """
CREATE TABLE IF NOT EXISTS intento_login(
  tipo TEXT NOT NULL CHECK (tipo IN ('email', 'ip')),
  valor TEXT NOT NULL,
  fallos INTEGER NOT NULL CHECK (fallos >= 0),
  inicio_ventana INTEGER NOT NULL,
  bloqueado_hasta INTEGER,
  PRIMARY KEY(tipo, valor),
  CHECK (bloqueado_hasta IS NULL OR bloqueado_hasta >= inicio_ventana)
) STRICT
"""


@dataclass(frozen=True)
class Limites:
    """Límites del ingreso (ver config.py, variables MAPA_LOGIN_*)."""

    max_fallos_email: int = 5
    max_fallos_ip: int = 20
    ventana_seg: int = 900
    bloqueo_seg: int = 900


def normalizar_email(email: object) -> str | None:
    """Email como clave: `strip().lower()`; None si no es un string (solo cuenta la IP)."""
    return email.strip().lower() if isinstance(email, str) else None


class IntentosLogin:
    """Contadores de fallos de ingreso guardados en la tabla `intento_login`."""

    def __init__(self, con: sqlite3.Connection, limites: Limites):
        """`con` es una conexión abierta; cada operación que escribe hace commit."""
        self.con = con
        self.limites = limites

    def _claves(self, email: str | None, ip: str) -> list[tuple[str, str, int]]:
        """(tipo, valor, máximo de fallos) de las claves que cuentan."""
        claves = [("ip", ip or "desconocida", self.limites.max_fallos_ip)]
        if email is not None:
            claves.insert(0, ("email", email, self.limites.max_fallos_email))
        return claves

    def verificar(self, email: str | None, ip: str, ahora: int) -> int:
        """
        Segundos de bloqueo que faltan: el máximo entre las claves de email e
        IP con bloqueo vigente, o 0 si ninguna está bloqueada. No modifica nada.
        """
        restante = 0
        for tipo, valor, _ in self._claves(email, ip):
            fila = self.con.execute(
                "SELECT bloqueado_hasta FROM intento_login WHERE tipo = ? AND valor = ?",
                (tipo, valor),
            ).fetchone()
            if fila and fila[0] is not None and fila[0] > ahora:
                restante = max(restante, fila[0] - ahora)
        return restante

    def registrar_fallo(self, email: str | None, ip: str, ahora: int) -> None:
        """
        Suma un fallo a cada clave. Si la ventana venció, el fallo es el 1.º de
        una ventana nueva. Al llegar al máximo del tipo, bloquea la clave por
        `bloqueo_seg` y reinicia el contador.
        Pre: no hay bloqueo vigente (se llamó a `verificar` antes).
        """
        with self.con:
            for tipo, valor, maximo in self._claves(email, ip):
                fila = self.con.execute(
                    "SELECT fallos, inicio_ventana FROM intento_login WHERE tipo = ? AND valor = ?",
                    (tipo, valor),
                ).fetchone()
                if fila is None or ahora - fila[1] >= self.limites.ventana_seg:
                    fallos, inicio = 1, ahora
                else:
                    fallos, inicio = fila[0] + 1, fila[1]
                bloqueado = None
                if fallos >= maximo:
                    fallos, inicio, bloqueado = 0, ahora, ahora + self.limites.bloqueo_seg
                self.con.execute(
                    "INSERT INTO intento_login"
                    " (tipo, valor, fallos, inicio_ventana, bloqueado_hasta) VALUES (?, ?, ?, ?, ?)"
                    " ON CONFLICT(tipo, valor) DO UPDATE SET"
                    " fallos = excluded.fallos, inicio_ventana = excluded.inicio_ventana,"
                    " bloqueado_hasta = excluded.bloqueado_hasta",
                    (tipo, valor, fallos, inicio, bloqueado),
                )

    def registrar_exito(self, email: str, ip: str, ahora: int) -> None:
        """Borra la clave del email (el éxito la reinicia). La de la IP no cambia."""
        with self.con:
            self.con.execute(
                "DELETE FROM intento_login WHERE tipo = 'email' AND valor = ?", (email,)
            )

    def limpiar(self, ahora: int) -> int:
        """Borra los registros con la ventana vencida y sin bloqueo vigente. Devuelve cuántos."""
        with self.con:
            cursor = self.con.execute(
                "DELETE FROM intento_login WHERE ? - inicio_ventana >= ?"
                " AND (bloqueado_hasta IS NULL OR bloqueado_hasta <= ?)",
                (ahora, self.limites.ventana_seg, ahora),
            )
        return cursor.rowcount
