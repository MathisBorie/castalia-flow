<p align="center">
  <a href="https://castaliaflow.com"><img src="https://castaliaflow.com/assets/logo.svg" alt="Castalia Flow" height="72"></a>
</p>

<h1 align="center">Castalia Flow</h1>

<p align="center">
  <b>Le débit des rivières françaises sur 1 524 stations, prévu 5 jours à l'avance, avec sa marge d'erreur.</b><br>
  <a href="https://castaliaflow.com">castaliaflow.com</a> ·
  <a href="mailto:mathis.borie@castaliaflow.com">contact</a>
</p>

---

les animations suivantes sont recalculées tous les jours.


## Les rivières, de maintenant à 5 jours

<p align="center">
  <a href="https://castaliaflow.com"><img src="vignettes/carte.svg" alt="Carte des rivières suivies : le débit prévu de maintenant à 5 jours, rangé parmi les débits habituels de chaque rivière" width="560"></a>
</p>

Chaque station colore la carte autour d'elle. La couleur range le débit prévu parmi ceux des 5 dernières années à cet endroit, du bleu (très bas) au rouge (crue). Le curseur passe de maintenant à 5 jours.

## La Durance, les 5 prochains jours

<p align="center">
  <a href="https://castaliaflow.com"><img src="vignettes/durance.svg" alt="Prévision du débit de la Durance avec ses intervalles, reliée au débit mesuré" width="720"></a>
</p>

*Ces images se refont toutes seules à chaque nouvelle prévision. Toutes les prévisions sont sur [castaliaflow.com](https://castaliaflow.com).*

## Le service

| | |
|---|---|
| **Quoi** | le débit des rivières (m³/s), heure par heure, jusqu'à 5 jours |
| **Où** | 1 524 stations en France métropolitaine, rivières non barrées |
| **Quand** | nouvelle prévision 4 fois par jour |
| **Avec quelle confiance** | une fourchette « 1 chance sur 2 » et une fourchette « 95 chances sur 100 » |
| **Pour qui** | kayak et sports d'eau vive, pêche, gestionnaires de rivières, collectivités, assureurs |
| **Comment** | le site en libre accès ; une API pour brancher les prévisions sur vos outils (accès sur demande) |

## Ce que valent les prévisions

Notes médianes sur les rivières suivies, calculées sur des jours que le service n'a jamais vus, avec les prévisions météo telles qu'elles étaient publiées ce jour-là. Le détail rivière par rivière est sur le site.

| | J+1 | J+2 | J+3 | J+4 | J+5 |
|---|---|---|---|---|---|
| **NSE** (1 = parfait) | 0,94 | 0,87 | 0,83 | 0,80 | 0,77 |
| **POD** (crues vues) | 0,95 | 0,90 | 0,88 | 0,85 | 0,84 |
| **1 − FAR** (alertes justes) | 0,91 | 0,83 | 0,80 | 0,77 | 0,73 |
| **Bande « 1 chance sur 2 »** : débits dedans (visé 50 %) | 48 % | 47 % | 47 % | 47 % | 48 % |
| **Bande « 95 chances sur 100 »** : débits dedans (visé 95 %) | 92 % | 92 % | 92 % | 92 % | 92 % |

## Sources

Débits : Hub'Eau (Licence Ouverte). Météo : ECMWF (CC BY 4.0). Bassins versants : HydroSHEDS / BasinATLAS (CC BY 4.0).

## Avant Castalia Flow

Castalia Flow est la suite de mon premier projet sur la prévision hydraulique : **River Lab**, un site où l'on entraînait soi-même son modèle de prévision dans le navigateur. Ce premier travail n'est plus suivi, est de bien moins bonne qualité, mais le code du projet et les notebooks de recherche sont en libre accès, contrairement à Castalia Flow.

| | |
|---|---|
| [`archives/river_lab`](archives/river_lab) | le code, les carnets et les données de River Lab |
| [`docs`](docs) | le site River Lab, toujours en ligne : [mathisborie.github.io/river_level](https://mathisborie.github.io/river_level/) |
| [`river_project`](river_project) | les débuts de Castalia Flow : données, bassins versants, premiers modèles d'une station |
| [`recherche`](recherche/les_51_scenarios.md) | que valent les 51 scénarios de l'ECMWF à 7 jours ? |

---

<sub>© 2026 Castalia Flow — Mathis Borie. Tous droits réservés. Le code et les méthodes du service ne sont pas publics.</sub>
