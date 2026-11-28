"""
================================================================================
MODULE statistiques.py
================================================================================
Ce que l'espace d'administration montre : les appels à l'API (noté par l'API elle-même, un fichier JSON lignes par mois dans
``config.JOURNAL_API``) et les visites du site (journal de Caddy, ``config.JOURNAL_SITE``, et ses fichiers plus anciens à côté).

Un visiteur = une adresse IP et un navigateur dans la journée ; les robots (moteurs de recherche, outils) sont mis à part. Les adresses
IP ne sortent jamais de ce module : seuls des comptes sont renvoyés.
================================================================================
"""

import datetime as dt
import gzip
import json
from collections import Counter, defaultdict

from . import config

ROBOTS = ("bot", "crawl", "spider", "slurp", "curl", "wget", "python", "go-http", "httpx", "headless", "monitor", "uptime",
          "claude/")                             # le navigateur de l'application Claude : nos propres vérifications du site
PAGES = {"/": "accueil", "/index.html": "accueil", "/station.html": "station", "/api.html": "espace API"}


def noter_appel(identifiant, chemin, statut, duree_ms):
    """Ajoute une ligne au journal de l'API (fichier du mois)."""
    config.JOURNAL_API.mkdir(parents=True, exist_ok=True)
    t = dt.datetime.now(dt.timezone.utc)
    parties = chemin.strip("/").split("/")
    station = parties[1] if len(parties) >= 2 and parties[0] == "stations" else None
    ligne = {"t": t.isoformat(timespec="seconds"), "id": identifiant, "chemin": chemin, "station": station, "statut": statut,
             "ms": round(duree_ms)}
    with open(config.JOURNAL_API / f"{t:%Y-%m}.jsonl", "a") as f:
        f.write(json.dumps(ligne, ensure_ascii=False) + "\n")


def _depuis(jours):
    return (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=jours)).date().isoformat()


def appels_api(jours=30):
    """
    Les appels à l'API des `jours` derniers jours.

    Returns
    -------
    dict : ``par_client`` (identifiant -> total, refusés, dernier appel, appels par station), ``par_jour`` (jour -> client -> appels).
    """
    debut = _depuis(jours)
    clients = defaultdict(lambda: {"total": 0, "refuses": 0, "dernier": None, "stations": Counter()})
    par_jour = defaultdict(Counter)
    for f in sorted(config.JOURNAL_API.glob("*.jsonl")) if config.JOURNAL_API.exists() else []:
        if f.stem < debut[:7]:
            continue
        for ligne in f.read_text().splitlines():
            a = json.loads(ligne)
            if a["t"][:10] < debut:
                continue
            c = clients[a["id"] or "(sans identifiant)"]
            c["total"] += 1
            c["refuses"] += a["statut"] >= 400
            c["dernier"] = max(c["dernier"] or "", a["t"])
            if a["station"] and a["statut"] < 400:
                c["stations"][a["station"]] += 1
            par_jour[a["t"][:10]][a["id"] or "(sans identifiant)"] += 1
    return {"par_client": {i: {**c, "stations": dict(c["stations"].most_common())} for i, c in clients.items()},
            "par_jour": {j: dict(v) for j, v in sorted(par_jour.items())}}


def _lignes_site():
    """Les lignes du journal de Caddy, les plus anciennes d'abord (fichiers archivés compris, compressés ou non)."""
    d = config.JOURNAL_SITE.parent
    nom = config.JOURNAL_SITE.stem
    for f in sorted(d.glob(f"{nom}-*.log*")) + [config.JOURNAL_SITE]:
        if not f.exists():
            continue
        with (gzip.open(f, "rt") if f.suffix == ".gz" else open(f)) as entree:
            yield from entree


def visites_site(jours=30):
    """
    Les visites du site des `jours` derniers jours.

    Returns
    -------
    dict : ``par_jour`` (jour -> visiteurs, pages vues, robots), ``pages`` (page -> vues), ``stations`` (identifiant -> pages vues),
    ``disponible`` (False si le journal de Caddy n'existe pas ou n'est pas lisible).
    """
    if not config.JOURNAL_SITE.exists():
        return {"disponible": False, "par_jour": {}, "pages": {}, "stations": {}}
    debut = _depuis(jours)
    visiteurs, vues, robots = defaultdict(set), Counter(), Counter()
    pages, stations = Counter(), Counter()
    try:
        for ligne in _lignes_site():
            try:
                e = json.loads(ligne)
            except ValueError:
                continue
            r = e.get("request", {})
            uri = r.get("uri", "")
            chemin, _, requete = uri.partition("?")
            if chemin not in PAGES or e.get("status") != 200 or r.get("method") != "GET":
                continue
            jour = dt.datetime.fromtimestamp(e["ts"], dt.timezone.utc).date().isoformat()
            if jour < debut:
                continue
            agent = (r.get("headers", {}).get("User-Agent") or [""])[0]
            if any(m in agent.lower() for m in ROBOTS):
                robots[jour] += 1
                continue
            visiteurs[jour].add((r.get("client_ip") or r.get("remote_ip"), agent))
            vues[jour] += 1
            pages[PAGES[chemin]] += 1
            if PAGES[chemin] == "station":
                for morceau in requete.split("&"):
                    if morceau.startswith("id="):
                        stations[morceau[3:]] += 1
    except PermissionError:
        return {"disponible": False, "par_jour": {}, "pages": {}, "stations": {}}
    jours_vus = sorted(set(vues) | set(robots))
    return {"disponible": True,
            "par_jour": {j: {"visiteurs": len(visiteurs[j]), "pages": vues[j], "robots": robots[j]} for j in jours_vus},
            "pages": dict(pages.most_common()), "stations": dict(stations.most_common(30))}
