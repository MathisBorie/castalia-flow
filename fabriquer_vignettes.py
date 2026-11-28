"""Les deux images du README public, refaites avec ce que le site montre à tout visiteur (aucun identifiant).

    python fabriquer_vignettes.py [dossier_de_sortie]

GitHub n'exécute aucun programme dans un README : les images s'animent seules (SVG animé), comme si on touchait le site.
carte.svg : le niveau prévu de toutes les stations, en halos comme la carte du site dézoomée (une cloche de Gauss par station,
couleur moyenne pondérée par les cloches, opacité selon leur somme, coupés à la France, à moitié transparents sur le fond
OpenStreetMap) ; le curseur passe de maintenant à 5 jours (2 s par jour) ; sans animation, l'image montre « dans 3 jours ».
Le fond (vignettes/fond_carte.jpg) est fait une fois pour toutes : tuiles OpenStreetMap au zoom 7, cadre et projection de la carte.
durance.svg : la prévision de la Durance à La Clapière, qui passe d'elle-même par les trois vues du site
(Scénarios, Intervalles, Répartition, 3 s chacune), reliée au débit mesuré.
Mêmes couleurs, mêmes échelles et même calcul de la répartition que le site (index.html, station.html).
"""

import base64
import json
import math
import struct
import sys
import urllib.request
import zlib
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

SITE = "https://castaliaflow.com"
DURANCE = "52a0c9cee4b03f58295e6f8a"
SORTIE = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).parent / "vignettes")
PARIS = ZoneInfo("Europe/Paris")
POLICE = "font-family='-apple-system,Segoe UI,Helvetica,Arial,sans-serif'"
FOND, TRAIT, DOUX, BLEU = "#fbfaf7", "#eee8de", "#8a857c", "#2a78d6"
JOURS = ["lun.", "mar.", "mer.", "jeu.", "ven.", "sam.", "dim."]

# le niveau, comme la carte du site : part du temps où la rivière coule moins, échelle continue
ECHELLE_NIVEAU = [(0, "#4b4ac8"), (0.10, "#3490f8"), (0.25, "#27d7c3"), (0.50, "#6ffe67"), (0.75, "#ebd22e"),   # Turbo
                  (0.90, "#ff791c"), (0.99, "#c52a0b"), (1, "#940c00")]
HALO_SIGMA, HALO_PAS, HALO_OPACITE = 5.5, 2, 0.5      # comme le site : largeur des cloches au zoom 6 (px), pas de calcul, transparence
SANS_NIVEAU = "#7a8591"
PARTS = [0, .01, .05, .10, .25, .40, .50, .60, .75, .90, .95, .99, 1]
# la répartition, comme la page d'une station : blanc → bleu ciel → bleu → bleu marine
ECHELLE_DENSITE = [(0, (255, 255, 255)), (0.25, (198, 219, 239)), (0.5, (107, 174, 214)), (0.75, (33, 113, 181)), (1, (8, 48, 107))]
TERRELL = 1.144 * 6 ** -0.2


def lire(chemin):
    requete = urllib.request.Request(f"{SITE}/{chemin}", headers={"X-Castalia-Site": "1"})   # comme le site, en visiteur
    with urllib.request.urlopen(requete, timeout=120) as r:
        return json.load(r)


def instant(texte):
    t = datetime.fromisoformat(texte.replace("Z", "+00:00"))
    return t if t.tzinfo else t.replace(tzinfo=timezone.utc)


def heure(t):
    t = t.astimezone(PARIS)
    return f"{JOURS[t.weekday()]} {t:%d/%m à %Hh}"


def rgb(c):
    return tuple(int(c[i:i + 2], 16) for i in (1, 3, 5))


def melange(echelle, p):
    j = 1
    while j < len(echelle) - 1 and echelle[j][0] < p:
        j += 1
    (a, ca), (b, cb) = echelle[j - 1], echelle[j]
    ca, cb = (rgb(ca), rgb(cb)) if isinstance(ca, str) else (ca, cb)
    u = min(1, max(0, (p - a) / ((b - a) or 1)))
    return tuple(round(x + (y - x) * u) for x, y in zip(ca, cb))


def couleur_niveau(p):
    return SANS_NIVEAU if p is None else "#%02x%02x%02x" % melange(ECHELLE_NIVEAU, p)


def situer(q, xs):
    if q is None or not xs:
        return None
    if q <= xs[0]:
        return 0
    k = next((i for i, x in enumerate(xs) if x >= q), None)
    if k is None:
        return 1
    if xs[k] == xs[k - 1]:
        return PARTS[k]
    return PARTS[k - 1] + (PARTS[k] - PARTS[k - 1]) * (q - xs[k - 1]) / (xs[k] - xs[k - 1])


def tour(durees, debut):
    """CSS d'un tour en boucle : chaque vue visible pendant sa durée ; le tour commence à la vue `debut`.
    Sans animation (lecteur qui ne les joue pas), seule la vue `debut` est visible."""
    total = sum(durees)
    avant = sum(durees[:debut])
    css = [f".v{{opacity:0;animation:{total}s linear {-avant}s infinite}}", f".v{debut}{{opacity:1}}"]
    t = 0
    for i, d in enumerate(durees):
        a, b, e = 100 * t / total, 100 * (t + d) / total, 0.01
        pas = [(0, 0)] if a > 0 else []
        pas += [(max(a - e, 0), 0), (a, 1), (b - e, 1), (min(b, 100), 0)] + ([(100, 0)] if b < 100 else [])
        cles = " ".join(f"{p:.3f}%{{opacity:{o}}}" for p, o in pas)
        css.append(f"@keyframes k{i}{{{cles}}}.v{i}{{animation-name:k{i}}}")
        t += d
    return "<style>" + "".join(css) + "</style>"


# ------------------------------------------------------------------------------------------------------------------ la carte
def carte(index, prevus, france, fond):
    l = 560
    lon0, lon1, lat0, lat1 = -5.3, 9.8, 41.25, 51.15
    merc = lambda lat: math.log(math.tan(math.pi / 4 + math.radians(lat) / 2))   # comme la carte du site (Mercator)
    larg = l - 40
    haut_carte = larg * (merc(lat1) - merc(lat0)) / math.radians(lon1 - lon0)
    px = lambda lon: 20 + (lon - lon0) / (lon1 - lon0) * larg
    py = lambda lat: 20 + (merc(lat1) - merc(lat)) / (merc(lat1) - merc(lat0)) * haut_carte

    stations = [s for s in index["stations"] if s.get("lat") is not None]
    exemple = next(iter(prevus.values()))
    dates = [instant(d) for d in exemple["dates"]]
    maintenant = instant(index["construit_le"])
    vues = [0, 24, 48, 72, 96, 120]                                    # heures après la prévision ; 72 h = dans 3 jours
    curseur_y, x0c, x1c = 20 + haut_carte + 34, 70, l - 40

    def niveau(s, hh):
        if hh == 0:
            return s.get("niveau", {}).get("part")
        p = prevus.get(s["id"])
        return situer(p["debits"][hh // 8 - 1], s.get("parts_debit")) if p else None

    # les halos : la largeur des cloches du site au zoom 6, ramenée à la largeur de l'image
    sig = HALO_SIGMA * larg / ((lon1 - lon0) / 360 * 256 * 2 ** 6) / HALO_PAS
    nx, ny, rr = math.ceil(larg / HALO_PAS), math.ceil(haut_carte / HALO_PAS), math.ceil(3 * sig)
    centres = [((px(s["lon"]) - 20) / HALO_PAS, (py(s["lat"]) - 20) / HALO_PAS) for s in stations]

    def halos(valeurs):
        w, v = [0.0] * (nx * ny), [0.0] * (nx * ny)
        for (cx, cy), val in zip(centres, valeurs):
            if val is None:
                continue
            x0, y0 = round(cx), round(cy)
            gx = [(x, math.exp(-((x - cx) ** 2) / (2 * sig * sig))) for x in range(max(0, x0 - rr), min(nx - 1, x0 + rr) + 1)]
            for y in range(max(0, y0 - rr), min(ny - 1, y0 + rr) + 1):
                gy = math.exp(-((y - cy) ** 2) / (2 * sig * sig))
                for x, g in gx:
                    o = y * nx + x
                    w[o] += g * gy
                    v[o] += g * gy * val
        lignes = [bytearray(4 * nx) for _ in range(ny)]
        for o in range(nx * ny):
            if w[o] >= 1e-3:
                lignes[o // nx][4 * (o % nx):4 * (o % nx) + 4] = (*melange(ECHELLE_NIVEAU, v[o] / w[o]),
                                                                  round(240 * (1 - math.exp(-4 * w[o]))))
        image = base64.b64encode(png(nx, ny, lignes)).decode()
        return (f"<image href='data:image/png;base64,{image}' x='20' y='20' width='{larg}' height='{haut_carte:.1f}' "
                f"preserveAspectRatio='none' opacity='{HALO_OPACITE}' clip-path='url(#fr)'/>")

    contour = " ".join("M" + " L".join(f"{px(lon):.1f},{py(lat):.1f}" for lon, lat in anneau) + "Z"
                       for poly in france["coordinates"] for anneau in poly)
    groupes = []
    for i, hh in enumerate(vues):
        quand = "maintenant" if hh == 0 else f"dans {hh // 24} jour{'s' if hh > 24 else ''}"
        date = heure(maintenant) if hh == 0 else heure(dates[hh // 8 - 1])
        xc = x0c + (x1c - x0c) * hh / 120
        groupes.append(
            f"<g class='v v{i}'>{halos([niveau(s, hh) for s in stations])}"
            f"<circle cx='{xc:.1f}' cy='{curseur_y:.1f}' r='8' fill='#fff' stroke='{BLEU}' stroke-width='3'/>"
            f"<text x='{l / 2}' y='{curseur_y - 16:.1f}' font-size='15' font-weight='600' fill='#222' text-anchor='middle'>"
            f"Débit {quand} <tspan font-weight='400' fill='{DOUX}'>· {date}</tspan></text></g>")
    reperes = "".join(f"<line x1='{x0c + (x1c - x0c) * j / 5:.1f}' x2='{x0c + (x1c - x0c) * j / 5:.1f}' y1='{curseur_y - 5:.1f}' "
                      f"y2='{curseur_y + 5:.1f}' stroke='#cfc9bd'/><text x='{x0c + (x1c - x0c) * j / 5:.1f}' y='{curseur_y + 22:.1f}' "
                      f"font-size='11' fill='{DOUX}' text-anchor='middle'>{'maint.' if j == 0 else f'J+{j}'}</text>"
                      for j in range(6))
    arrets = "".join(f"<stop offset='{i / (len(ECHELLE_NIVEAU) - 1):.3f}' stop-color='{c}'/>" for i, (_, c) in enumerate(ECHELLE_NIVEAU))
    ly = curseur_y + 50
    bornes = "".join(f"<text x='{140 + 280 * j / 3:.0f}' y='{ly + 24:.1f}' font-size='11' fill='{DOUX}' text-anchor='middle'>{t}</text>"
                     for j, t in enumerate(["très bas", "normal", "hautes eaux", "crue"]))
    h = ly + 52
    return (f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 {l} {h:.0f}' {POLICE}>"
            f"{tour([2] * 6, 3)}"
            f"<defs><linearGradient id='n'>{arrets}</linearGradient>"
            f"<clipPath id='fr'><path clip-rule='evenodd' d='{contour}'/></clipPath>"
            f"<clipPath id='cadre'><rect x='20' y='20' width='{larg}' height='{haut_carte:.1f}' rx='8'/></clipPath></defs>"
            f"<rect width='{l}' height='{h:.0f}' rx='12' fill='{FOND}'/>"
            f"<image href='data:image/jpeg;base64,{base64.b64encode(fond).decode()}' x='20' y='20' width='{larg}' "
            f"height='{haut_carte:.1f}' preserveAspectRatio='none' clip-path='url(#cadre)'/>"
            f"<line x1='{x0c}' x2='{x1c}' y1='{curseur_y:.1f}' y2='{curseur_y:.1f}' stroke='#cfc9bd' stroke-width='4' "
            f"stroke-linecap='round'/>{reperes}{''.join(groupes)}"
            f"<text x='{20 + larg - 4}' y='{20 + haut_carte - 5:.1f}' font-size='9' fill='#555' text-anchor='end'>© OpenStreetMap</text>"
            f"<rect x='140' y='{ly:.1f}' width='280' height='10' rx='5' fill='url(#n)'/>{bornes}"
            f"<text x='{l / 2}' y='{h - 8:.1f}' font-size='11' fill='{DOUX}' text-anchor='middle'>{f'{len(stations):,}'.replace(',', ' ')} stations · "
            f"le débit prévu, rangé parmi les débits des 5 dernières années · castaliaflow.com</text></svg>")


# ---------------------------------------------------------------------------------------------------------------- la Durance
def png(largeur, hauteur, pixels):
    """PNG RGBA à partir d'une liste de lignes d'octets (sans bibliothèque)."""
    brut = b"".join(b"\x00" + bytes(ligne) for ligne in pixels)
    bloc = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)
    return (b"\x89PNG\r\n\x1a\n" + bloc(b"IHDR", struct.pack(">IIBBBBB", largeur, hauteur, 8, 6, 0, 0, 0))
            + bloc(b"IDAT", zlib.compress(brut, 9)) + bloc(b"IEND", b""))


def repartition(courbes, x, y, gauche, droite, haut, bas, pas=2):
    """Où passent les scénarios, calculé comme sur le site : à chaque instant, une cloche par scénario (largeur de Terrell,
    repliée à 0 m³/s), rapportée à son maximum. Renvoie une image PNG en data: et son cadre."""
    nx, ny = math.ceil((droite - gauche) / pas), math.ceil((bas - haut) / pas)
    tx = lambda px: x.inverse(px)
    qs = [y.inverse(haut + (r + 0.5) * pas) for r in range(ny)]
    lignes = [bytearray(4 * nx) for _ in range(ny)]
    n = len(courbes)
    for i in range(nx):
        t = tx(gauche + (i + 0.5) * pas)
        if t < courbes[0][0][0] or t > courbes[0][-1][0]:
            continue
        q = []
        for c in courbes:
            j = 1
            while j < len(c) - 1 and c[j][0] < t:
                j += 1
            (ta, ya), (tb, yb) = c[j - 1], c[j]
            u = (t - ta) / (tb - ta) if tb > ta else 0
            q.append(max(0.0, ya + u * (yb - ya)))
        m = sum(q) / n
        v = sum((a - m) ** 2 for a in q) / (n - 1)
        hh = max(1e-3 * max(m, 1e-3), TERRELL * math.sqrt(v))
        f = [0.0 if y0 < 0 else sum(math.exp(-0.5 * ((y0 - a) / hh) ** 2) + math.exp(-0.5 * ((y0 + a) / hh) ** 2) for a in q)
             for y0 in qs]
        fmax = max(f) or 1
        for r, s in enumerate(f):
            if s > 0:
                lignes[r][4 * i:4 * i + 4] = (*melange(ECHELLE_DENSITE, s / fmax), round(225 * min(1, 4 * s / fmax)))
    image = base64.b64encode(png(nx, ny, lignes)).decode()
    return (f"<image href='data:image/png;base64,{image}' x='{gauche}' y='{haut}' width='{nx * pas}' height='{ny * pas}' "
            f"preserveAspectRatio='none'/>")


class Axe:
    def __init__(self, a, b, pa, pb):
        self.a, self.b, self.pa, self.pb = a, b, pa, pb

    def __call__(self, v):
        return self.pa + (v - self.a) / (self.b - self.a) * (self.pb - self.pa)

    def inverse(self, p):
        return self.a + (p - self.pa) / (self.pb - self.pa) * (self.b - self.a)


def durance(station, prevision, traj, recents):
    t0 = instant(prevision["instant"]).timestamp()
    ech = prevision["echeances"]
    # le débit mesuré : les 3 jours d'avant, au pas de la page (mesures de la fiche, puis celles de l'heure)
    mesures = {}
    for m in (station["mesures"], recents):
        debut = instant(m["debut"]).timestamp()
        for k, q in enumerate(m["q"]):
            if q is not None:
                mesures[debut + k * m["pas_h"] * 3600] = q
    dernier = max((t for t in mesures if t <= t0 + 5.5 * 86400), default=None)
    t = max(t0, dernier) if dernier else t0
    avant = sorted((x, q) for x, q in mesures.items() if t - 3 * 86400 <= x <= t)
    depart = [avant[-1]] if avant else []
    futur = [(t0 + e["echeance_h"] * 3600, e) for e in ech if t0 + e["echeance_h"] * 3600 > t]
    serie = lambda f: depart + [(x, f(e)) for x, e in futur]
    courbes = [depart + [(t0 + h * 3600, q[k]) for k, h in enumerate(traj["echeances_h"]) if t0 + h * 3600 > t]
               for q in traj["trajectoires"]]

    vals = [q for _, q in avant] + [v for _, e in futur for v in (e["debit"], *e["ic50"], *e["ic95"])]
    haut_q = max(1.3 * max(vals), 1.1 * max(max(q) for q in traj["trajectoires"]))
    l, h, g, dr, hh, bb = 720, 400, 56, 20, 92, 64
    x = Axe(t - 3 * 86400, t0 + 5.3 * 86400, g, l - dr)
    y = Axe(0, haut_q, h - bb, hh)
    trait = lambda pts: " ".join(f"{x(a):.1f},{y(b):.1f}" for a, b in pts)
    bande = lambda cle: trait(serie(lambda e: e[cle][1])) + " " + trait(serie(lambda e: e[cle][0])[::-1])

    pas_q = next(s for s in (1, 2, 5, 10, 20, 25, 50, 100, 200, 250, 500, 1000) if haut_q / s <= 6)
    grille = "".join(f"<line x1='{g}' x2='{l - dr}' y1='{y(q):.1f}' y2='{y(q):.1f}' stroke='{TRAIT}'/>"
                     f"<text x='{g - 8}' y='{y(q) + 4:.1f}' font-size='11' fill='{DOUX}' text-anchor='end'>{q}</text>"
                     for q in range(0, int(haut_q) + 1, pas_q))
    minuit = datetime.fromtimestamp(x.a, PARIS).replace(hour=0, minute=0, second=0) + timedelta(days=1)
    jours = "".join(f"<line x1='{x(j.timestamp()):.1f}' x2='{x(j.timestamp()):.1f}' y1='{hh}' y2='{h - bb}' stroke='{TRAIT}'/>"
                    f"<text x='{x(j.timestamp() + 43200):.1f}' y='{h - bb + 18}' font-size='11' fill='{DOUX}' "
                    f"text-anchor='middle'>{JOURS[j.weekday()]} {j:%d/%m}</text>"
                    for d in range(9) for j in [minuit + timedelta(days=d)] if j.timestamp() + 43200 < x.b)
    prevu = f"<polyline points='{trait(serie(lambda e: e['debit']))}' fill='none' stroke='{BLEU}' stroke-width='2.5' stroke-linejoin='round'/>"
    vues = {
        "densite": (repartition(courbes, x, y, x(courbes[0][0][0]), l - dr, hh, h - bb),
                    "Où passent nos 300 scénarios : plus c'est foncé, plus ils sont nombreux."),
        "ic": (f"<polygon points='{bande('ic95')}' fill='{BLEU}' fill-opacity='.13'/>"
               f"<polygon points='{bande('ic50')}' fill='{BLEU}' fill-opacity='.30'/>{prevu}",
               "La bande foncée contient le débit une fois sur deux, la bande claire 95 fois sur 100."),
        "scenarios": ("".join(f"<polyline points='{trait(c)}' fill='none' stroke='{BLEU}' stroke-opacity='.14' stroke-width='1'/>"
                              for c in courbes) + prevu,
                      "Chaque ligne fine est un débit possible : 300 scénarios, refaits toutes les 6 heures."),
    }
    noms = [("densite", "Répartition"), ("ic", "Intervalles"), ("scenarios", "Scénarios")]
    groupes = []
    for i, cle in enumerate(["scenarios", "ic", "densite"]):      # l'ordre du défilé, 3 s chacune
        dessin, legende = vues[cle]
        boutons = "".join(
            f"<rect x='{g + 104 * j}' y='44' width='100' height='28' rx='6' fill='{BLEU if c == cle else '#fff'}' stroke='{BLEU}'/>"
            f"<text x='{g + 104 * j + 50}' y='62' font-size='12.5' text-anchor='middle' "
            f"fill='{'#fff' if c == cle else BLEU}'>{nom}</text>" for j, (c, nom) in enumerate(noms))
        groupes.append(f"<g class='v v{i}'>{dessin}{boutons}<text x='{g}' y='{h - 14}' font-size='12' fill='#555'>"
                       f"{legende}</text></g>")
    return (f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 {l} {h}' {POLICE}>{tour([3, 3, 3], 0)}"
            f"<rect width='{l}' height='{h}' rx='12' fill='{FOND}'/>"
            f"<text x='{g}' y='28' font-size='16' font-weight='600' fill='#222'>La Durance à La Clapière (Embrun)</text>"
            f"<text x='{l - dr}' y='28' font-size='12' fill='{DOUX}' text-anchor='end'>débit en m³/s · prévision du "
            f"{heure(datetime.fromtimestamp(t0, timezone.utc))}</text>{grille}{jours}{''.join(groupes)}"
            f"<polyline points='{trait(avant)}' fill='none' stroke='#0b0b0b' stroke-width='2' stroke-linejoin='round'/>"
            f"<line x1='{x(t):.1f}' x2='{x(t):.1f}' y1='{hh}' y2='{h - bb}' stroke='#9a958c' stroke-dasharray='4 4'/>"
            f"<text x='{x(t) - 6:.1f}' y='{hh + 12}' font-size='11' fill='{DOUX}' text-anchor='end'>mesuré</text>"
            f"<text x='{x(t) + 6:.1f}' y='{hh + 12}' font-size='11' fill='{DOUX}'>prévu</text>"
            f"<text x='{l - dr}' y='{h - 14}' font-size='11' fill='{DOUX}' text-anchor='end'>castaliaflow.com</text></svg>")


if __name__ == "__main__":
    SORTIE.mkdir(parents=True, exist_ok=True)
    index = lire("donnees/stations.json")
    prevus = {p["station"]: p for p in lire("api/forecasts?model=lstm-lora")}
    fond = (Path(__file__).parent / "vignettes" / "fond_carte.jpg").read_bytes()
    (SORTIE / "carte.svg").write_text(carte(index, prevus, lire("assets/france.json"), fond), encoding="utf-8")
    (SORTIE / "durance.svg").write_text(durance(lire(f"donnees/stations/{DURANCE}.json"), lire(f"api/stations/{DURANCE}/forecast"),
                                                lire(f"api/stations/{DURANCE}/trajectories"),
                                                lire(f"donnees/debits/{DURANCE}.json")), encoding="utf-8")
    print("écrit :", *(f"{p.name} ({p.stat().st_size // 1024} ko)" for p in sorted(SORTIE.glob("*.svg"))))
