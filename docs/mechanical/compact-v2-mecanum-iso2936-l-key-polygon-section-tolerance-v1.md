# Compact V2 — contrôle L-key avec section polygonale AF4 et tolérance du coude

**Date :** 28 décembre 2026  
**Statut :** `ISO2936_L_KEY_ANGLE_TOLERANCE_SWEEP_COMPLETE_NO_INTERFERENCE`  
**Décision :** le balayage de 144 configurations de clé L a été répété avec une section polygonale à 12 sommets, contrainte par l'AF maximal 4,00 mm et le sur-coins maximal 4,53 mm. Les 234 intersections exactes testées restent nulles. La proximité BVH minimale est de 1,751 mm à 92°, très proche de l'écran précédent par cercle circonscrit (1,752 mm).

## 1. Pourquoi remplacer le tube circulaire

Le premier balayage de clé L utilisait un tube circulaire de rayon `e_max/2 = 2,265 mm` le long du centreline. Ce tube est une enveloppe circonscrite conservatrice de la clé hexagonale et donne une borne d'encombrement, mais il surestime les coins entre les plats.

Le présent contrôle construit une section polygonale à 12 sommets à partir de deux dimensions ISO :

- apothème `AF_max/2 = 2,000 mm` ;
- rayon circonscrit `e_max/2 = 2,265 mm`.

Les douze sommets sont placés aux intersections des six droites de plats et du cercle de rayon maximal. Les petits segments qui relient deux intersections autour d'un coin approximent une troncature/arrondi. C'est plus proche de la section d'une clé que le cercle, mais ne représente toujours pas le rayon de coin exact d'une référence fabricant.

## 2. Cas et méthode

Le même centreline L-key et le même balayage angulaire sont conservés :

- huit têtes M6 sur la variante V4 ;
- six orientations de la clé dans l'empreinte (0°, 60°, 120°, 180°, 240°, 300°) ;
- trois angles de coude (89°, 90°, 92°), suivant ISO 2936:2014 ;
- 144 configurations totales ;
- 147 maillages obstacles proxy par configuration.

Le profil 12 sommets est transporté le long des branches et de l'arc du coude, avec un repère local lié au plan de pliage. Les recouvrements AABB sont contrôlés par booléen Blender `INTERSECT / Exact`. La proximité entre sommets et triangles des objets proches est mesurée par BVH dans les deux sens ; elle reste échantillonnée et non analytique.

## 3. Résultats

| Angle de coude | Cas | Booléens Exact | Volumes positifs > 10⁻⁶ mm³ | Distance BVH minimale |
|---:|---:|---:|---:|---:|
| 89° | 48 | 78 | 0 | 2,036 mm |
| 90° | 48 | 78 | 0 | 1,943 mm |
| 92° | 48 | 78 | 0 | 1,751 mm |
| **Total** | **144** | **234** | **0** | **1,751 mm** |

Les 144 maillages polygonaux sont fermés/manifold. Les 234 paires AABB candidates sont toutes vérifiées par booléen Exact et ne présentent aucun volume positif. La proximité minimale reste au coin `Front | 13`, vers `KEEP_OUT_front_under_cover_left`, pour la branche longue à 92° et l'orientation de 60°.

## 4. Comparaison avec le tube circulaire

Les 144 cas sont comparés au rapport du balayage circulaire précédent avec les mêmes coins, angles et orientations. Les nombres de recouvrements AABB et les classifications des intersections sont identiques. Les distances BVH par groupe et par cas concordent à moins de 0,002 mm. La valeur minimale passe de 1,752 mm (tube circulaire) à 1,751 mm (profil polygonal).

Le contrôle confirme que le résultat d'encombrement n'était pas uniquement un artefact du tube circulaire. L'écart de proximité reste néanmoins une mesure discrète de maillage et ne représente pas une tolérance continue.

## 5. Limites

- La section polygonale respecte AFmax et sur-coins max, mais n'est pas un plan CAO fournisseur ; les rayons de coin, chanfreins, traitements, tolérances et corrélation de fabrication sont absents.
- Le profil femelle est toujours représenté par des limites nominales/minimales de référence ; aucun détail de chanfrein d'entrée ni de relief de coin du vrai logement n'est ajouté.
- Le centreline angulaire conserve `l2` projeté et la longueur droite de `l1` selon une construction paramétrique ; le dessin exact du pliage d'un fabricant peut différer.
- Les composants et keep-outs véhicule sont des proxies en pose nominale ; pas de suspension, braquage, déformation, main, poignée, swing, accès de service ou essai physique.

**Décision :** la section polygonale reste sans interférence dans les 144 cas de l'écran, avec 1,751 mm de proximité BVH minimale. Ce résultat ne sélectionne pas un outil ni n'accepte l'accès réel. Aucune libération structurelle, fabrication ou opération chargée ; `ROB-02` reste `BLOCKED`.

## 6. Reproduction

```bash
blender -b -t 2 --python simulation/experiments/mechanical-design/audit_compact_v2_mecanum_iso2936_L_key_polygon_section_tolerance_v1.py
python3 -m pytest -q tests/test_mecanum_iso2936_L_key_polygon_section_tolerance_v1.py
```

Artefacts :
- Audit : `simulation/experiments/mechanical-design/audit_compact_v2_mecanum_iso2936_L_key_polygon_section_tolerance_v1.py`
- Rapport : `simulation/results/compact_v2_mecanum_iso2936_L_key_polygon_section_tolerance_v1.json`
- Cas AABB/Exact : `simulation/results/compact_v2_mecanum_iso2936_L_key_polygon_section_tolerance_v1.csv`
- Test : `tests/test_mecanum_iso2936_L_key_polygon_section_tolerance_v1.py`
- Comparaison cercle : `simulation/results/compact_v2_mecanum_iso2936_L_key_bend_angle_tolerance_v1.json`

## 7. Références normatives

ISO 2936:2014, Tableau 1 — AF et sur-coins de clé mâle AF4 ; Figure 1 — angle et rayon de coude. Les limites reprises sont celles des écrans précédents, sans sélection d'un fabricant.
