"""Normas INECEL, del Ministerio y de la EEQ para redes de distribución del Ecuador.

    import normas_inecel as ni
    db = ni.abrir()
    ni.ficha(db, '3CP')
"""
from .consulta import (Aviso, abrir, buscar, camara, conductor, ducto, demanda, descifrar, despiece, equivalencia, ficha, filas, materiales,  # noqa: F401
                       poste, pozo, reglas, requisitos, seleccionar, soterrada, transformador, unidad, zanja)
