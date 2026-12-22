<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Profil unidirectionnel crémaillère–cliquet TR24×5 — prototype dynamique V1

Date : 20 décembre 2026  
Statut : **prototype de contact cinématique et dynamique simplifié ; ni conception finale, ni dimensionnement matériel, ni qualification de sécurité.**

## 1. Objet de cette itération

Cette itération remplace les tablettes rectangulaires du premier prototype par une denture unidirectionnelle explicite. Le profil de dent est un prisme trapézoïdal convexe avec :

- une rampe inclinée d'approche pour repousser le cliquet pendant la montée ;
- un nez court ;
- une face supérieure horizontale qui reprend l'effort vertical lorsque le chariot tente de redescendre.

Le cliquet est représenté par une bille de contact sur un coulisseau horizontal rappelé par ressort. Ce n'est pas encore un cliquet pivotant : le pivot, la butée, la retenue positive et la géométrie de ressort ne sont pas conçus.

## 2. Conditions et base de charge

La masse mobile du modèle est de 720 kg, soit 7 063,2 N sous 9,81 m/s². Elle vient du scénario historique non vérifié :

1 600 kg × 60 % de charge avant ÷ 2 roues avant × facteur dynamique 1,5.

Cette valeur n'est ni une mesure de charge par roue ni une donnée constructeur confirmée. Elle doit être remplacée par la charge réelle de la variante de véhicule visée.

Le levage d'essai est commandé à 5 mm/s, cohérent avec le profil cinématique de référence déjà utilisé dans le projet. Le moteur principal est coupé lorsque le coulisseau du cliquet atteint l'un des trois niveaux de rétraction mesurés : 0,5, 1,5 ou 2,5 mm. Les deux ressorts restent actifs. Pour les cas à défaut simple, le contact d'un côté est neutralisé et l'autre côté doit reprendre seul la charge.

## 3. Géométrie et modèle de contact

| Paramètre | Valeur du prototype |
|---|---:|
| Pas vertical entre dents | 3,0 mm |
| Enveloppe horizontale de dent | 4,0 mm |
| Rayon de bille de contact | 0,75 mm |
| Position X du cliquet engagé | 58,0 mm |
| Course de rétraction du coulisseau | 8,0 mm |
| Raideur de ressort linéarisée | 10 000 N/m |
| Pas d'intégration principal | 25 µs |
| Masse équivalente mobile | 720 kg |

Le contact entre la bille et les dents est explicite dans MuJoCo ; aucune contrainte d'égalité ne verrouille le coulisseau vertical. Le rapport de contact sépare la force normale, sa composante verticale et la composante transmise par la face de retenue presque horizontale.

Le démarrage d'ascension a été aligné sur le niveau supérieur de la dent initiale afin d'éviter un chevauchement géométrique initial qui gonflait artificiellement l'effort de passage sur la rampe.

## 4. Injection de perte d'entraînement pendant la montée

Neuf scénarios ont été exécutés : trois phases de rétraction, chacune avec les deux cliquets disponibles, puis avec le cliquet gauche neutralisé et avec le cliquet droit neutralisé.

| Rétraction au moment de la coupure | Configuration | Descente nette maximale | Pointe sur le cliquet actif | Charge verticale finale reprise |
|---:|---|---:|---:|---:|
| 0,5 mm | Deux cliquets | 0,004 mm | 15,82 kN | 7,23 kN |
| 0,5 mm | Un seul cliquet | 0,023 mm | 17,63 kN | 7,13 kN |
| 1,5 mm | Deux cliquets | 0,276 mm | 13,70 kN | 7,07 kN |
| 1,5 mm | Un seul cliquet | 0,322 mm | 20,73 kN | 7,07 kN |
| 2,5 mm | Deux cliquets | 0,873 mm | 23,80 kN | 7,27 kN |
| 2,5 mm | Un seul cliquet | 0,948 mm | 34,23 kN | 7,17 kN |

Les valeurs « un seul cliquet » ont été calculées séparément pour la neutralisation du côté gauche et du côté droit ; les résultats sont symétriques dans cette géométrie idéale.

Dans les neuf cas, le contact sur une face de retenue est détecté et le rapport charge reprise / poids modélisé reste supérieur à 1,00 dans les résultats finaux. La descente la plus importante de cet échantillon est de 0,948 mm, pour une rétraction de 2,5 mm et un seul cliquet opérationnel.

La pointe de contact correspond à la rigidité et au contact du modèle, pas à une contrainte admissible. Le maximum de 34,23 kN doit être considéré comme un effort de dépistage à reprendre dans un modèle structurel plus complet.

## 5. Passage en montée puis perte d'entraînement en position levée

Une seconde séquence fait passer les cliquets sur la rampe à 5 mm/s, atteint la consigne de 27,75 mm, puis coupe le moteur principal.

| Grandeur | Résultat |
|---|---:|
| Départ | 21,75 mm |
| Hauteur avant coupure | 27,756 mm |
| Déplacement avant maintien après coupure | 0,095 mm |
| Force de pointe de retenue après coupure | 7,741 kN par côté |
| Force finale de retenue | 3,533 kN par côté |
| Charge verticale totale reprise | 7,066 kN |
| Rétraction maximale du cliquet pendant la montée | 2,760 mm |
| Force normale de pointe pendant le passage sur rampe | 10,02 kN par côté |

Les deux cliquets portent la charge modélisée après la coupure. Cette séquence confirme une continuité cinématique entre le passage sur la rampe, le retour du ressort et l'appui sur la face de retenue dans ce modèle. Elle ne valide pas le cycle réel ni l'usure du contact.

## 6. Sensibilité numérique

Le cas de défaut le plus défavorable (rétraction 2,5 mm, un cliquet neutralisé) a été relancé avec le pas d'intégration divisé par deux :

- 25 µs : 34,235 kN ;
- 12,5 µs : 34,207 kN ;
- écart relatif : environ 0,082 %.

Cela vérifie la stabilité numérique de cette sortie dans le modèle retenu. Cela ne valide pas la fidélité physique du profil, de la raideur de contact, du ressort ou des ancrages.

## 7. Interprétation et limites

Le prototype montre que le profil unidirectionnel peut laisser passer la montée et reprendre une descente lorsque le moteur est coupé, y compris dans les cas où un seul côté reste actif. La course de descente obtenue dans ces neuf scénarios est inférieure à 1 mm.

Les efforts de choc restent élevés, jusqu'à environ 34,2 kN sur un seul côté. Les forces de passage sur la rampe atteignent aussi environ 10 kN par côté. Ces valeurs imposent une analyse détaillée avant toute sélection de matière ou de géométrie industrielle.

Limites non levées :

1. Le prisme de denture est un profil conceptuel simplifié, pas une dent normalisée ni une pièce CAO de fabrication.
2. Le cliquet est un coulisseau avec bille, pas un levier pivotant ; pivot, butée, anti-éjection et retenue positive absents.
3. Le ressort est une raideur de joint linéarisée ; précharge, fatigue, température et tolérances ne sont pas étudiées.
4. Le chariot ne possède qu'une translation verticale ; roulis, lacet, jeu de guidage, défaut d'alignement et répartition dissymétrique sont exclus.
5. Les rails sont fixés au monde rigide ; flexion des dents/rails, vis, soudures, boulons, arrachement et souplesse du bâti ne sont pas analysés.
6. Les 720 kg restent une hypothèse non confirmée.
7. Pas de FEA, calcul de fatigue, tolérances, usure, rebond, contamination ou essai physique instrumenté.
8. Le relâchement contrôlé pour redescendre, la défaillance commune des deux rails et la rupture du bras de support global ne sont pas simulés.

## 8. Livrables

- Script : `simulation/experiments/dynamics/run_tr24x5_one_way_rack_pawl_tooth_profile_v1.py`
- Modèle MJCF : `simulation/models/sensitivity/tr24x5_one_way_rack_pawl_tooth_profile_v1/tr24x5_one_way_rack_pawl_tooth_profile_v1.xml`
- CSV : `simulation/results/tr24x5_one_way_rack_pawl_tooth_profile_v1/tr24x5_one_way_rack_pawl_tooth_profile_v1.csv`
- JSON : `simulation/results/tr24x5_one_way_rack_pawl_tooth_profile_v1/tr24x5_one_way_rack_pawl_tooth_profile_v1.json`
- Tests : `tests/test_tr24x5_one_way_rack_pawl_tooth_profile_v1.py`

**Conclusion de l'itération :** le principe de capture est cohérent dans le modèle simplifié, mais les efforts imposent maintenant une vraie vérification de résistance et de chemin de charge. Aucun cliquet ni rail n'est dimensionné, sélectionné, fabriqué ou autorisé pour lever un véhicule.
