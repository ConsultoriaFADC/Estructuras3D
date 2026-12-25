"""Acceso a inecel.db que comparten consulta.py y soterradas.py."""
import sqlite3
from pathlib import Path

BASE = Path(__file__).resolve().parent / 'inecel.db'
ATTACH = 24           # SQLITE_ATTACH; el módulo sqlite3 no exporta la constante antes de Python 3.11


class Aviso(Exception):
    """La consulta no tiene respuesta; el mensaje explica por qué."""


def abrir(ruta=BASE):
    if not Path(ruta).exists():
        raise Aviso('Falta inecel.db: ejecute «python3 normas/construir.py».')
    db = sqlite3.connect(f'{Path(ruta).resolve().as_uri()}?mode=ro', uri=True)
    db.row_factory = sqlite3.Row
    # mode=ro protege la base, pero ATTACH y VACUUM INTO podrían crear o leer otros archivos.
    db.set_authorizer(lambda accion, *_: sqlite3.SQLITE_DENY if accion == ATTACH else sqlite3.SQLITE_OK)
    return db


def filas(db, sql, *p):
    return [dict(r) for r in db.execute(sql, p)]


def enlace(db, doc, pag=None):
    r = db.execute('SELECT url FROM documentos WHERE id = ?', (doc,)).fetchone()
    return None if r is None else r[0] + (f'#page={pag}' if pag else '')
