<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Nettoyage du dépôt — état au 11 décembre 2026

## Dernière opération

- Rendus supprimés : **122 fichiers**, 32.34 Mio.
- Frames de simulation supprimées : **347 fichiers PNG**, 105.44 Mio, dans 7 dossiers temporaires.
- Générateur combiné obsolète retiré : video/build_supermarket_mechanical_proof_v12.py (25346 octets).
- Les CSV, JSON et NPZ numériques de simulation/results/ ont été conservés.
- Aucun fichier suivi par Git n’a été supprimé dans cette opération.

## Rendus conservés

- assets/renders/ contient maintenant **147 fichiers**, environ **57.3 Mio**.
- Les vues CAD et mécanismes, les planches techniques, les rendus d’inspection sélectionnés, les graphiques de simulation et le studio mécanique V7 sont conservés.
- Ont été retirés : six vues de l’ancienne scène de parking, les planches de contacts des films V1–V3, les captures vidéo intermédiaires, les tests de caméra, les keyframes, les versions studio V1–V6 et les anciens rendus de transmission V1/V2.

## Résultats de simulation conservés

- simulation/results/ contient **98 fichiers de résultats numériques** (39 CSV, 49 JSON et 10 NPZ), environ **10.44 Mio** ; le dossier contient aussi son README de politique de conservation.
- Les résultats tabulaires CSV, les synthèses JSON et les tableaux d’états NPZ restent disponibles.
- Les séquences PNG générées par les simulateurs sont retirées et régénérables depuis leurs scripts. Le .gitignore couvre désormais tous les dossiers *_frames*.

## Suppressions effectuées précédemment par le propriétaire

- Les dossiers assets/parking_world_v1/, assets/approved-demos/ et ma validation/ ont été supprimés manuellement après le premier nettoyage.
- Plusieurs vidéos MP4 et GIF d’animations mécaniques ont aussi été supprimées manuellement ; VIDEO_REBUILD_DEPENDENCIES_2026-12-11.md décrit l’état des dépendances du film maître V3.
- Les suppressions antérieures de la quarantaine et les déplacements des anciens exports restent consignés dans CLEANUP_MANIFEST_2026-12-11.csv.

## Documentation créée ou corrigée

- RENDER_CLEANUP_MANIFEST_2026-12-11.csv : liste, tailles, empreintes SHA-256 et raisons des rendus supprimés.
- SIMULATION_FRAME_CLEANUP_MANIFEST_2026-12-11.csv : liste et empreintes des frames supprimées, avec leur script de régénération.
- assets/renders/README.md et simulation/results/README.md : règles de conservation et de régénération.
- Les documents sur l’ancien parking sont explicitement signalés comme historiques.

## État global du dépôt

- Fichiers courants : **547**.
- Taille courante hors .git, caches et environnements : **118.7 Mio**.
- Aucun commit ni push effectué.
