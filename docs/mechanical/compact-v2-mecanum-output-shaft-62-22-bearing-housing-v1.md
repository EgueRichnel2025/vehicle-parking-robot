# Compact V2 Mecanum — logements de roulements des arbres de sortie Ø22 (V1)

**Date : 31 décembre 2026**  
**Statut : candidat de packaging géométrique ; roulement, ajustements, retenues et dimensionnement non approuvés.**

## 1. Objectif et continuité des scènes

La PR #54 a fermé l'étude de couverture des appuis annulaires OD32/ID22,4 sur les huit arbres de sortie Ø22. Cette étape remplace les repères annulaires légers par une architecture de packaging autour d'un roulement catalogue de 22 mm d'alésage, afin de vérifier si deux supports peuvent être logés dans l'épaisseur de 40 mm des longerons proxy.

Les scènes source et amont restent intactes. Le candidat est une scène dérivée distincte :

- `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_output_shaft_62_22_bearing_housing_candidate_v1.blend`
- constructeur : `simulation/experiments/mechanical-design/build_compact_v2_mecanum_62_22_bearing_housing_v1.py`
- validateur après réouverture indépendante : `simulation/experiments/mechanical-design/validate_compact_v2_mecanum_output_shaft_62_22_bearing_housing_v1.py`
- rapport machine : `simulation/results/compact_v2_mecanum_output_shaft_62_22_bearing_housing_v1.json`
- export des seize positions : `simulation/results/compact_v2_mecanum_output_shaft_62_22_bearing_housing_v1.csv`
- validation indépendante : `simulation/results/compact_v2_mecanum_output_shaft_62_22_bearing_housing_v1_validation.json`

## 2. Référence catalogue étudiée — SKF 62/22

La référence prise comme enveloppe dimensionnelle est le roulement rigide à billes SKF 62/22, une rangée :

| Caractéristique catalogue | Valeur |
|---|---:|
| Alésage nominal `d` | 22 mm |
| Diamètre extérieur nominal `D` | 50 mm |
| Largeur nominale `B` | 14 mm |
| Déviation de l'alésage | −0,010 / 0 mm |
| Déviation du diamètre extérieur | −0,011 / 0 mm |
| Déviation de largeur | −0,12 / 0 mm |
| Charge dynamique de base `C` | 14 kN |
| Charge statique de base `C₀` | 7,65 kN |
| Vitesse de référence (version ouverte) | 30 000 tr/min |
| Vitesse limite (version ouverte) | 19 000 tr/min |
| Vitesse limite de la variante 2RS1 | 9 000 tr/min |

Sources fabricant : [SKF 62/22 — fiche produit](https://www.skf.com/group/products/rolling-bearings/ball-bearings/deep-groove-ball-bearings/productid-62%2F22?Information=true) ; [SKF 62/22-2RS1 — fiche produit étanche](https://www.skf.com/uk/products/rolling-bearings/ball-bearings/deep-groove-ball-bearings/productid-62%2F22-2RS1).

Ces données décrivent la référence catalogue, pas la capacité admissible de notre assemblage. Les valeurs `C`, `C₀` et de vitesse ne constituent pas, à elles seules, un dimensionnement : il faut connaître les réactions réelles, les cycles, la vitesse, la durée de vie, la lubrification, la température et les conditions de montage. La version ouverte catalogue est sans joint et sans lubrifiant spécifié ; la variante 2RS1 est munie de joints des deux côtés et graissée. Aucune des deux versions n'est sélectionnée ou autorisée à l'achat dans cette étude.

## 3. Architecture géométrique candidate

Huit arbres reçoivent chacun deux sièges — un côté INBOARD et un côté OUTBOARD — soit seize enveloppes de roulement et huit manchons de logement intégrés aux quatre longerons.

| Paramètre CAD | Valeur de l'étude |
|---|---:|
| Enveloppe catalogue du roulement | Ø22 × Ø50 × 14 mm |
| Manchon annulaire intégré | Ø64 extérieur / Ø44 intérieur |
| Longueur axiale du manchon | 40 mm |
| Logement de dégagement de l'enveloppe extérieure | Ø50,1 mm |
| Profondeur de chaque poche de siège | 14,2 mm |
| Épaisseur radiale nominale autour des poches | 6,95 mm |
| Jeu radial nominal de l'enveloppe CAD | 0,05 mm |
| Entraxe des centres des deux enveloppes | environ 26 mm |
| Espace entre les faces internes des enveloppes | environ 12 mm |

Le jeu de 0,05 mm est une marge géométrique entre une enveloppe nominale Ø50 et un passage Ø50,1 pour éviter une coïncidence booléenne fragile. Il n'est ni un ajustement recommandé, ni une tolérance de fabrication, ni une validation de la bague extérieure. Il faudra fixer la tolérance du logement, la rugosité, la circularité, la coaxialité et le type d'ajustement selon la charge et la fonction de l'anneau extérieur.

Le trou axial central est représenté en Ø44. Les sièges sont deux poches opposées de Ø50,1 × 14,2 mm ; la profondeur supplémentaire de 0,2 mm sert au volume de packaging et ne constitue pas une retenue axiale. Il reste environ 11,8 mm de matière axiale entre les fonds nominaux des deux poches, tandis que l'espace libre entre les deux enveloppes de largeur nominale 14 mm vaut environ 12 mm.

## 4. Résultats de géométrie et de réouverture

- 8 arbres, 4 longerons candidats, 8 manchons, 16 enveloppes de roulement.
- Les quatre rails sont fermés/manifold, à une composante, sans arête de bord ni arête non-manifold.
- Les seize enveloppes de roulement sont des solides annulaires fermés/manifold.
- Les booléens exacts ne détectent aucune intersection volumique positive entre les seize enveloppes et les rails portant leurs sièges.
- Les huit arbres restent dégagés des rails modifiés selon les booléens exacts.
- Huit manchons de diagnostic complets ont été reconstruits indépendamment ; leurs 32 intersections avec les enveloppes de réducteurs, moyeux et carriers correspondantes ne montrent aucune pénétration volumique positive.
- La scène sauvegardée a été rouverte dans Blender et les contrôles de topologie, de sièges, de manchons adjacents et d'arbres ont été répétés. La validation indépendante passe.
- Le SHA-256 de la scène d'entrée est identique avant et après la construction et la validation.

### Point d'attention majeur : débord du manchon

Le manchon OD64 centré sur l'arbre a un débord supérieur d'environ **23 mm au-dessus du sommet du longeron proxy**. Sa marge inférieure n'est que d'environ 6 mm au-dessus de la face inférieure du proxy. Ce profil est un renflement important, non une section de châssis validée. Il doit être confronté à la vraie géométrie du longeron, aux obstacles, à l'usinabilité, à la masse et au chemin de charge avant d'être retenu.

## 5. Ce qui reste explicitement non résolu

- Aucun roulement physique n'est inséré dans la scène : les seize objets sont des enveloppes dimensionnelles rigides.
- L'arbre nominal Ø22 n'a pas de tolérance, d'état de surface ou de dureté spécifiés ; l'ajustement de la bague intérieure n'est pas vérifié contre la déviation réelle de l'alésage du roulement.
- L'ajustement de la bague extérieure dans le siège Ø50,1 n'est pas défini ; le jeu CAD de 0,05 mm n'est pas une prescription.
- La retenue axiale de la bague extérieure et la retenue de la bague intérieure/arbre sont toutes deux absentes.
- L'architecture cinématique (qui tourne : arbre, bague intérieure, galet ou ensemble) n'est pas figée dans cette étude.
- L'étanchéité, la lubrification, le précharge éventuel, la température, le spectre de charge et la durée de vie ne sont pas définis.
- Le support span change par rapport à l'appui externe précédent : l'entraxe des supports passe à environ 26 mm. La flexion d'arbre et la distribution de charge doivent être réévaluées.
- Le longeron reste un proxy simplifié de 560 × 40 × 42 mm. Les débords locaux, le matériau, la méthode de fabrication et le raccord au châssis réel sont inconnus.
- Aucune FEA, vérification de contrainte, validation de fatigue, mesure physique, essai chargé ou libération de fabrication n'est inclus.

## 6. Prochaines portes de validation

1. Définir l'architecture de rotation et les tolérances réelles de l'arbre Ø22, y compris dureté et état de surface si la portée de l'arbre intervient dans le montage.
2. Choisir l'exécution ouverte ou étanche (ou une autre référence) selon l'environnement, les vitesses et la maintenance, sans confondre cela avec une validation de charge.
3. Établir les ajustements de la bague intérieure et extérieure, la chaîne de tolérances, la coaxialité, le faux-rond, la circularité et la rugosité.
4. Définir la retenue axiale des deux bagues et vérifier les efforts axiaux/radiaux réellement transmis.
5. Remplacer le longeron proxy par une coupe de châssis autoritative et résoudre le débord supérieur de 23 mm, les épaisseurs, l'usinage et le raccord structurel.
6. Mesurer les réactions et vitesses du mécanisme, puis calculer la durée de vie et les marges statiques/dynamiques avant FEA et essais.

**Décision :** garder la géométrie comme étude de packaging uniquement. `ROB-02` et `MOB-01` restent `BLOCKED`. Aucun choix de roulement, ajustement, achat, libération structurelle, fabrication ou fonctionnement chargé n'est autorisé.
