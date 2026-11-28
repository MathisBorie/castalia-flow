"""
================================================================================
MODULE verrou.py
================================================================================
Écrire les caches sans risque quand plusieurs processus s'en servent (le producteur en calcule deux rivières à la fois, le site se
reconstruit en même temps) :

- `verrou` : un seul processus à la fois dans un bloc qui lit, complète puis réécrit un fichier partagé (une table de couverture,
  le cache d'un carreau ou d'une station). Verrou du système (``fcntl.flock``) sur un fichier ``<nom>.verrou`` à côté : rendu tout
  seul si le processus s'arrête. Réentrant dans un processus : un bloc déjà dans le verrou peut le reprendre sans se bloquer
  (compté par chemin, pour tout le processus).
- `remplacer` : écrire un fichier d'un coup (fichier provisoire propre au processus, puis renommage) : un lecteur ne voit jamais un
  fichier à moitié écrit, un arrêt en pleine écriture ne laisse jamais un fichier coupé.
================================================================================
"""

import fcntl
import os
from contextlib import contextmanager
from pathlib import Path

_TENUS = {}
"""Chemin du fichier de verrou -> [fichier ouvert, profondeur] : les verrous tenus par ce processus."""


@contextmanager
def verrou(chemin):
    """
    Un seul processus à la fois pour `chemin` (le fichier protégé, qui peut ne pas exister encore).

    Examples
    --------
    >>> with verrou(cache / "couverture.csv"):
    ...     couv = lire(); couv.loc[...] = ...; remplacer(cache / "couverture.csv", couv.to_csv)
    """
    cle = str(Path(chemin).with_name(Path(chemin).name + ".verrou"))
    if cle in _TENUS:                                      # déjà tenu par ce processus : on le reprend
        _TENUS[cle][1] += 1
        try:
            yield
        finally:
            _TENUS[cle][1] -= 1
        return
    Path(cle).parent.mkdir(parents=True, exist_ok=True)
    f = open(cle, "a")
    fcntl.flock(f, fcntl.LOCK_EX)
    _TENUS[cle] = [f, 1]
    try:
        yield
    finally:
        del _TENUS[cle]
        fcntl.flock(f, fcntl.LOCK_UN)
        f.close()


def remplacer(chemin, ecrire):
    """Écrit `chemin` avec ``ecrire(provisoire)`` dans un fichier à côté, propre au processus, puis le renomme d'un coup (vu le
    2026-10-26 : un cache coupé par un redémarrage ; le 2026-10-27 : deux constructions du site qui mélangeaient leurs octets)."""
    chemin = Path(chemin)
    chemin.parent.mkdir(parents=True, exist_ok=True)
    provisoire = chemin.with_name(f"{chemin.name}.{os.getpid()}.provisoire")
    ecrire(provisoire)
    os.replace(provisoire, chemin)
