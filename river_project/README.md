# river_project — les débuts de Castalia Flow

Une partie du travail qui a suivi River Lab (automne 2026) : les données, leur analyse, l'arbre des bassins versants et les premiers
modèles d'une station. Ce n'est **pas** le code du service en ligne : les modèles d'aujourd'hui, la météo de prévision et le service
restent privés, et ces carnets ne se relancent pas seuls. On peut les lire avec leurs tableaux et leurs graphiques.

| | |
|---|---|
| `src/bassins.py` | l'arbre des bassins versants (BasinATLAS) au-dessus d'une station |
| `src/hydro.py`, `src/station.py` | les débits mesurés d'une station (lit les fichiers déjà téléchargés) |
| `src/statistiques.py` | les notes des prévisions |
| `notebooks/1_donnees` | une rivière et ses données, la météo archivée, les débits |
| `notebooks/2_analyse_des_donnees` | corrélations, le débit en fréquences, Fourier |
| `notebooks/3_atlas_stations_familles` | l'arbre des bassins et les carreaux météo, combien de carreaux |
| `notebooks/4_gb_une_station` | le criblage des variables, l'écart au débit actuel, les crues et les pluies anciennes |
