# Pré-étude des architectures de guidage captif du bras avant V1

Date : 14 décembre 2026
Statut : comparaison analytique préliminaire — aucune géométrie qualifiée ni fabrication autorisée.

## 1. Objectif

La V5 du télescope utilise des profils U ouverts et de petits patins de guidage. Le dépistage structurel a montré que le couple de flexion produit des réactions très élevées aux deux stations de guidage, et que la géométrie ne définit pas de retenue anti-soulèvement continue capable de reprendre la réaction opposée.

Cette étude compare quatre concepts de guidage captif, sans modifier la scène Blender V5 :
- référence U ouverte V5 ;
- caisson fermé avec cassettes de glissement opposées ;
- deux rails fermés avec chariot captif et deux blocs de roulement par station ;
- variante à deux rails avec entraxe de guidage et blocs plus grands.

## 2. Base de charge et méthode

L'hypothèse existante de 420 kg par coin de roue est conservée uniquement pour comparer les architectures. Elle provient du modèle V10 et n'est ni une pesée ni une limite constructeur vérifiée.

Deux cas sont analysés avec le multiplicateur de dépistage 1,5 :
- partage idéal entre deux semelles : 3,089 kN par semelle ;
- perte de partage, une semelle reprend le coin entier : 6,178 kN.

Pour chaque interface, le moment idéal vaut charge de semelle × distance entre la charge et l'interface. La réaction d'un couple de guidage est estimée par moment / distance entre stations. La pression moyenne est ensuite réaction / surface totale des blocs actifs d'une station.

La répartition égale entre les blocs d'une station est une hypothèse. La flexibilité, les défauts d'alignement, les tolérances et la raideur réelle peuvent concentrer la charge sur un seul bloc.

## 3. Résultats de comparaison

Le cas défavorable présenté est celui où une seule semelle reprend le coin entier, à 6,178 kN. L'interface I1 Base/Stage 1 est dimensionnante par son bras de levier de 563,897 mm.

| Architecture | Entraxe des stations | Recouvrement requis | Blocs actifs par station | Surface de chaque bloc | Pression moyenne idéale maximale |
|---|---:|---:|---:|---:|---:|
| V5 U ouverte (référence) | 34 mm | 60 mm | 1 | 18 × 14 mm | 406,61 MPa |
| Caisson captif | 80 mm | 100 mm | 2 | 40 × 30 mm | 18,15 MPa |
| Deux rails captifs | 100 mm | 120 mm | 2 | 50 × 40 mm | 8,71 MPa |
| Deux rails, entraxe étendu | 120 mm | 140 mm | 2 | 50 × 50 mm | 5,81 MPa |

Les valeurs sont des pressions moyennes de demande, pas des contraintes admissibles ni des résultats de contact non linéaire. Pour la V5, 406,61 MPa correspond au cas de perte de partage ; le cas égal-share précédent donnait environ 203,3 MPa.

## 4. Architecture retenue pour l'étude CAO suivante

Le concept à deux rails fermés avec 100 mm entre centres des stations est retenu comme prochaine hypothèse CAO.

Description fonctionnelle proposée :
- deux rails télescopiques fermés, parallèles et reliés par des traverses rigides ;
- à chaque station, deux blocs de guidage latéralement séparés, un par rail ;
- chaque bloc possède des surfaces de roulement opposées (supérieure et inférieure) pour empêcher le soulèvement et reprendre les deux sens de réaction ;
- blocs remplaçables et réglables, sans supposer qu'un patin POM donné est déjà qualifié ;
- butées de course indépendantes et retenue mécanique positive contre l'extraction accidentelle.

Dans le cas de perte de partage, la première station de guidage demande environ 34,84 kN. En supposant une répartition parfaite entre deux blocs, chacun reprendrait environ 17,42 kN. Sur une face de 50 × 40 mm, la pression moyenne calculée est 8,71 MPa.

Cette architecture doit conserver le chemin de charge dans les deux directions : les blocs actifs à l'une des stations travaillent sur une face opposée à celle sollicitée à l'autre station. Les surfaces supérieures et inférieures doivent être mécaniquement captives, et non simplement posées sur une semelle ouverte.

## 5. Conséquence sur la course et l'encombrement

Avec des blocs de 20 mm de longueur et un entraxe de 100 mm, le recouvrement géométrique minimal est de 120 mm. En conservant une course de 123 mm, la longueur nominale d'un profil passerait approximativement de 186 à 246 mm (+60 mm).

Un proxy unidimensionnel de rangement donne environ 263,84 mm au lieu de 203,84 mm. Ce chiffre est seulement l'enveloppe V5 mesurée augmentée de la variation de recouvrement ; il ne constitue pas une validation CAO de l'encombrement. Les traverses, moteurs, câbles, butées, fixations, interfaces de pivot et collisions entre rails n'y sont pas inclus.

La variante à 120 mm d'entraxe demanderait 140 mm de recouvrement et environ 266 mm de longueur de profil, avec un proxy de rangement de 283,84 mm. Elle réduit davantage la pression moyenne, mais augmente la longueur et la masse à vérifier.

## 6. Décisions

1. La V5 U ouverte reste une référence cinématique seulement ; son chemin de charge n'est pas accepté.
2. Le concept à deux rails captifs et 100 mm d'entraxe est le candidat prioritaire pour une maquette CAO indépendante.
3. Le recouvrement devra être augmenté à au moins 120 mm si la course de 123 mm est conservée avec des blocs de 20 mm.
4. Le partage égal entre deux blocs est une hypothèse de calcul, pas une garantie. La conception devra vérifier un bloc chargé de façon inégale et les tolérances d'assemblage.
5. Aucun matériau de patin, roulement, rail, fixation ou soudure n'a d'admissible choisi. Aucune pression moyenne ne vaut qualification.
6. Ne pas intégrer la proposition dans la scène V5 de référence avant le dimensionnement de la section, la torsion, les parois locales, les attaches de blocs, l'actionnement, les butées, la retenue positive et la vérification des collisions sur le mouvement complet.

## 7. Livrables et validation logicielle

- Script : `simulation/experiments/mechanical-design/captured_telescope_guide_architecture_screen_v1.py`
- Résultats JSON : `simulation/results/captured_telescope_guide_architecture_screen_v1.json`
- Résultats CSV : `simulation/results/captured_telescope_guide_architecture_screen_v1.csv`

Le script génère 4 architectures, 24 lignes de calcul détaillées et 120 points de sensibilité. Les contrôles intégrés vérifient les charges, la cohérence géométrique des recouvrements et le résultat de pression de l'architecture prioritaire.

## 8. Limites

Pas de CAO de la nouvelle architecture, pas de FEA, pas de calcul de fatigue, flambement, torsion, flexion locale, résistance des soudures/vis, pression de contact de Hertz, fluage/usure des polymères, durée de vie, précharge, frottement, échauffement, sensibilité aux saletés, ni essai chargé. Les charges réelles du véhicule et les limites de son étiquette GVWR/GAWR restent à relever. Cette étude n'autorise ni fabrication ni levage d'un véhicule.


## Révision de la géométrie détaillée

La maquette CAO séparée V1 utilise finalement des blocs de guidage de 50 mm de longueur (au lieu du bloc hypothétique de 20 mm utilisé pour le classement initial), avec 100 mm entre stations. Le recouvrement géométrique minimal de la version détaillée passe donc à 150 mm. Pour les profils de 264 mm, le recouvrement nominal à pleine extension est de 165,368 mm. Cette mise à jour détaillée prime sur le proxy d'encombrement de 20 mm de la comparaison initiale. Voir `docs/mechanical/front-arm-twin-rail-captured-guide-study-v1.md` et son rapport de validation.
