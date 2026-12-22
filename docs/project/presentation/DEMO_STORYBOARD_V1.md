<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Storyboard — Démonstration complète Vehicle Parking Robot
Version : 1.0
Date : 10 décembre 2026
Durée cible indicative : 2 min 30 à 4 min, ajustable au montage.

## Intention
Raconter une histoire technique en deux passages : d'abord la difficulté d'un stationnement conventionnel dans une place étroite, ensuite la prise en charge et le déplacement automatisés par deux plateformes coordonnées. Le spectateur doit comprendre à la fois ce qu'il voit et comment le système sait quoi faire.

## Séquence 1 — Présenter le parking
**Plan 1 — Vue générale aérienne**
- Parking moderne, propre, éclairage naturel.
- Marquages au sol, rangées de voitures et zones piétonnes.
- Quelques personnes marchent dans les allées piétonnes, à distance des véhicules.
- Une seule place libre se trouve entre deux voitures stationnées.

**Plan 2 — Arrivée du véhicule**
- Caméra à hauteur humaine puis vue latérale.
- Le véhicule approche de la place.
- Montrer la faible marge de manœuvre.

## Séquence 2 — Illustrer le problème
**Plan 3 — Tentative de stationnement**
- Le véhicule avance, recule et corrige sa trajectoire.
- La caméra alterne entre vue arrière et vue latérale.
- À très faible vitesse, un contact contrôlé survient avec l'un des véhicules voisins.
- Le véhicule s'arrête immédiatement ; afficher un bref indicateur de contact.
- Ne pas faire de dégâts spectaculaires ni impliquer de piéton.

**Plan 4 — Reset**
- Retour visuel au même parking et à la même position initiale.
- Texte discret : « Reprenons avec un stationnement robotisé ».

## Séquence 3 — Conducteur et transfert de contrôle
**Plan 5 — Zone de prise en charge**
- Le véhicule rejoint une zone dégagée devant la rangée.
- Il s'immobilise.
- Le conducteur descend, ferme le véhicule et marche vers une zone piétonne protégée.
- Montrer une confirmation système : zone de travail libre / mission autorisée.
- Les conditions exactes d'immobilisation du véhicule et de libération de sa transmission restent une décision de conception à définir.

## Séquence 4 — Approche des plateformes
**Plan 6 — Vue générale**
- Deux plateformes quittent leur zone d'attente.
- Une plateforme est affectée à chaque essieu selon l'architecture de travail actuelle.
- Elles approchent à vitesse réduite.

**Plan 7 — Vue supérieure avec HUD**
- Afficher le repère du véhicule, les plateformes, leurs positions et orientations.
- Afficher les distances d'alignement et les zones de sécurité.
- Montrer que les plateformes corrigent leur position avant de s'engager.

**Plan 8 — Vue caméra embarquée**
- Montrer l'image perçue par une caméra placée sur une plateforme.
- Superposer détection des pneus, obstacles bas, bord du châssis et distance estimée.
- Afficher une confiance de détection ou un état de capteur, pas une fausse précision métrique non validée.

## Séquence 5 — Caméra sous le véhicule : la prise des pneus
**Plan 9 — Descente caméra**
- La caméra plonge sous le bas de caisse.
- Passer d'une vue extérieure à une vue technique du dessous.
- Éclairer visuellement les zones de contact, sans rendre transparentes des pièces qui devraient être opaques dans une caméra réelle ; une vue éclatée peut être proposée ensuite.

**Plan 10 — Insertion**
- Montrer les plateformes qui entrent sous le véhicule.
- Gros plans sur les dégagements entre plateforme, plancher, roues et composants du dessous.
- Afficher le contrôle de collision et la confirmation d'alignement.

**Plan 11 — Engagement autour des pneus**
- Montrer le déplacement des bras/mécanismes.
- Les rouleaux et galets s'approchent des pneus.
- Les capteurs de contact confirment la prise de chaque roue.
- Montrer un indicateur par roue : non alignée, contact établi, prise confirmée.

**Plan 12 — Levage**
- Gros plan sur les vis TR24×5, les cales inclinées, les galets suiveurs et les rouleaux.
- Animation synchronisée des deux côtés.
- Montrer la montée progressive et les courses mesurées.
- Le verrouillage mécanique est représenté avec son état.
- La caméra remonte et révèle le véhicule soutenu par les deux plateformes.

## Séquence 6 — Montrer la perception et la localisation
**Plan 13 — Caméra principale + incrustations techniques**
- Les plateformes et le véhicule sont visibles.
- À côté, afficher la carte du parking.
- Montrer les observations LiDAR, les objets détectés par caméra, la position estimée, l'orientation et la cible.
- Afficher trajectoire planifiée et trajectoire suivie.
- Petit encart expliquant les sources : LiDAR/caméra, encodeurs et IMU.

**Plan 14 — Vue robot**
- Montrer ce que détecte la plateforme en mouvement.
- Les obstacles fixes et dynamiques sont identifiés.
- Faire entrer un piéton dans une zone de prudence, à distance sûre du véhicule.
- Les plateformes ralentissent ou s'arrêtent, attendent que la zone soit libre, puis reprennent après autorisation.

## Séquence 7 — Transport coordonné
**Plan 15 — Vue latérale fluide**
- Les deux plateformes déplacent ensemble le véhicule.
- Le véhicule reste centré et stable dans le modèle.
- Montrer les changements d'orientation et les corrections.
- La vue supérieure affiche la trajectoire vers la place cible.

**Plan 16 — Vue technique**
- Afficher les vitesses des plateformes, leur écartement, leur orientation et les états de mission.
- Montrer un indicateur de synchronisation.
- En cas d'écart dépassant le seuil de simulation, arrêt coordonné avant de poursuivre.

## Séquence 8 — Dépose
**Plan 17 — Approche de la place de destination**
- Alignement final dans la place libre.
- Contrôle des marges et de la zone de dépose.

**Plan 18 — Descente et libération**
- Les mécanismes abaissent les roues jusqu'au sol.
- Les capteurs simulés confirment le contact au sol.
- Les verrous sont libérés uniquement après confirmation de stabilité.
- Les bras/rouleaux se rétractent.

**Plan 19 — Retrait**
- Les plateformes ressortent de sous le véhicule et se dirigent vers leur zone d'attente.
- La caméra montre le véhicule stationné dans la place choisie.

## Séquence 9 — Conclusion
**Plan 20 — Vue générale**
- Vue aérienne du parking.
- Mettre en parallèle le problème de manœuvre conventionnelle et la séquence automatisée.
- Résumer les fonctions : prise des pneus, levage, localisation, navigation, transport coordonné et dépose.
- Ajouter une mention discrète : « Prototype numérique — validation physique à venir ».

## Caméras à construire
1. CAM_MAIN : vue générale du parking.
2. CAM_APPROACH : arrivée et approche du véhicule.
3. CAM_SIDE : manœuvre latérale et transport.
4. CAM_TOP : vue supérieure avec trajectoires.
5. CAM_UNDERBODY : vue sous le véhicule.
6. CAM_ROBOT_FRONT : vue embarquée avant d'une plateforme.
7. CAM_ROBOT_SIDE : vue embarquée latérale.
8. CAM_MECHANISM : gros plan sur le mécanisme de levage.
9. CAM_HUD : cadrage destiné aux indicateurs techniques.

## Éléments HUD à afficher
- État global de mission.
- Position et orientation estimées de chaque plateforme.
- Position du véhicule et cible.
- Distances d'approche.
- Objets détectés et zones de sécurité.
- Carte/occupation du parking.
- Trajectoire planifiée et trajectoire suivie.
- État des contacts des pneus.
- Course de levage et état du verrouillage.
- Vitesse des plateformes et état de synchronisation.
- État des capteurs et alarmes.

## Règles de mise en scène
- Les personnes restent hors de la zone robotisée pendant l'insertion, le levage et le transport.
- La collision de la première séquence est lente, contrôlée et clairement illustrative.
- Aucun plan ne doit suggérer qu'une simulation vaut validation réelle.
- Les vues techniques doivent rester lisibles ; utiliser une vue éclatée séparée plutôt que de masquer artificiellement les obstacles à une caméra réaliste.
- Garder les mêmes dimensions, matériaux, positions et états mécaniques entre les angles de caméra.
- Tous les mouvements visibles doivent venir d'états de simulation ou d'animations liées à la chronologie du système, pas d'un montage qui ferait croire à une autonomie inexistante.
