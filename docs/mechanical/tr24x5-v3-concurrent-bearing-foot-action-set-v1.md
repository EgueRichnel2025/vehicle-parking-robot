# TR24x5 V3 — jeu concurrent d'actions partielles aux neuf pieds de paliers

## Objet

Ce registre rassemble dans un même scénario les actions partielles provenant des neuf pieds de paliers du module V3 : quatre pieds des deux vis, trois pieds de l'arbre transversal et deux pieds de l'arbre d'entrée moteur.

Le rapprochement se fait par identifiant de scénario V4, puis par les deux signes possibles de poussée axiale du grand engrenage central. On obtient 384 scénarios V4 de base × 2 alternatives axiales = **768 scénarios concurrents**, chacun avec neuf lignes d'interface, soit **6 912 lignes CSV**.

## Couverture des interfaces

| Sous-ensemble | Pieds couverts |
|---|---|
| Vis 1 | 7204 DB/O commun ; NU204 flottant |
| Vis 2 | 7204 DB/O commun ; NU204 flottant |
| Arbre transversal | NU204 gauche ; 7204 DB/O central commun ; NU204 droite |
| Arbre d'entrée moteur | 6204 localisant ; NU204 flottant |

Chaque scénario conserve le même cas de couple, la même répartition de couple des vis, le même sens de rotation, les mêmes choix de signes radiaux et la même variante axiale centrale entre tous les sous-ensembles. Les charges des vis sont dupliquées entre les deux variantes axiales centrales lorsque ces charges ne dépendent pas de ce signe.

## Enveloppes radiales (tous les scénarios)

Les axes radiaux dépendent de l'orientation de chaque arbre dans le repère mécanique du module.

| Interface | Axes radiaux | Minimum | Maximum |
|---|---|---:|---:|
| Vis 1 — pied fixe 7204 DB/O | X, Z | 14,40 N | 252,57 N |
| Vis 1 — pied flottant NU204 | X, Z | 4,51 N | 10,97 N |
| Vis 2 — pied fixe 7204 DB/O | X, Z | 26,07 N | 286,43 N |
| Vis 2 — pied flottant NU204 | X, Z | 4,06 N | 11,42 N |
| Arbre transversal — NU204 gauche | Y, Z | 29,15 N | 301,87 N |
| Arbre transversal — 7204 DB/O central | Y, Z | 96,42 N | 305,19 N |
| Arbre transversal — NU204 droite | Y, Z | 41,46 N | 332,11 N |
| Moteur — 6204 localisant | X, Z | 76,10 N | 222,95 N |
| Moteur — NU204 flottant | X, Z | 161,70 N | 466,91 N |

Ces valeurs sont des enveloppes de résultantes radiales calculées sur des alternatives préliminaires. Elles ne sont ni des charges admissibles, ni des charges de dimensionnement approuvées, ni des vérifications de durée de vie des roulements.

## Traitement des efforts axiaux

Les composantes connues sont conservées sans forcer leur combinaison :

- Aux pieds fixes des vis, l'effort axial dû à la maille d'engrenage est indiqué séparément de la poussée de vis estimée statiquement par le modèle de coin. Cette dernière est une magnitude non signée ; aucune somme arbitraire n'est effectuée.
- Au pied central 7204 DB/O de l'arbre transversal, l'action axiale résultante est au niveau du groupe de roulements. Le partage entre les deux rangées n'est pas connu.
- Au pied 6204 moteur, la réaction axiale est conditionnelle à la fonction de localisation prévue dans le concept. Les épaulements, retenues et ajustements ne sont pas encore qualifiés.
- Les pieds NU204 sont traités comme flottants axialement selon le concept ; aucune réaction axiale n'y est imposée.

Les composantes inconnues restent `null`. Elles ne sont jamais remplacées par zéro.

## Références de moment

Les moments calculés sont conservés au centre géométrique du pied. Pour les paires DB/O, le couple associé à l'espacement des deux stations est inclus. Les moments créés par le transfert entre axe du roulement, semelle du pied et surface de contact de la plaque ne sont pas connus et restent `null`.

## Les quatre entretoises de plaque restent non chargées

Le registre de géométrie comporte quatre entretoises entre le module et le portique, mais ce calcul ne distribue pas les efforts des neuf pieds vers ces entretoises. Il manque notamment le modèle de contact module-plaque, la rigidité de la plaque, les raideurs des liaisons, les surfaces d'appui et les assemblages réels. Les réactions au niveau d'un pied ne sont donc pas copiées dans les entretoises.

## Limites et décision

- Les engrenages restent des volumes coniques sans dentures ; la position réelle de contact, la main de denture, le jeu et les lignes d'action ne sont pas qualifiés.
- Les répartitions de couple V4 viennent d'un modèle statique réduit d'excentricité et de frottement ; elles ne sont pas mesurées.
- Les modèles poutres idéalisent les appuis et n'incluent pas la raideur, le jeu et les contacts des logements de roulements.
- Les masses de carters, engrenages, accouplements et retenues ne sont pas entièrement représentées.
- Le partage axial des rangées DB/O, les chemins de retenue et les ajustements sont non définis.
- Les efforts des quatre entretoises, les efforts de contact de la plaque et les torseurs complets des fixations ne sont pas disponibles.

Le résultat est un **jeu concurrent d'actions partielles aux pieds**, et non neuf torseurs complets à six composantes. Il sert à la traçabilité et à la suite de l'analyse ; il n'autorise ni le dimensionnement des connexions, ni la FEA locale de la plaque, ni la fabrication ou l'utilisation pour lever un véhicule.
