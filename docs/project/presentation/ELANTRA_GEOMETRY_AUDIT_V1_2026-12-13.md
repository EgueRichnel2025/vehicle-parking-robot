# Hyundai Elantra 2024 Sketchfab — géométrie et compatibilité

Date du contrôle : 13 décembre 2026  
Source : modèle Sketchfab « Hyundai Elantra 2024 » de zapkolenko07, licence CC BY 4.0.  
Fichier : `assets/models/vehicles/free_sources/sketchfab_zapkolenko07/hyundai_elantra_2024.glb`.

## Résumé de l'import

- Import Blender 5.2.5 réussi.
- 133 objets maillés importés, 23 matériaux GLB, environ 318 299 triangles.
- Le GLB source reste intact. La scène Blender d'inspection corrige l'orientation en transformant les maillages dans la scène, sans modifier le GLB.
- Scène : `cad/vehicle/blender/sketchfab_elantra_2024_inspection_v1.blend`.
- Vues orthographiques : `assets/renders/sketchfab_elantra_2024_{front,rear,side,top}_ortho.png`.
- Planche des quatre vues : `assets/renders/sketchfab_elantra_2024_orthographic_review_v1.png`.
- Mesures brutes JSON : `assets/renders/sketchfab_elantra_2024_geometry_audit_v1.json`.

## Mesures issues de la géométrie

| Mesure | Modèle Sketchfab | Hyundai USA 2025 SE | Écart modèle - référence |
|---|---:|---:|---:|
| Longueur | 4,7289 m | 4,6761 m | +52,8 mm (+1,13 %) |
| Largeur carrosserie, sans les cinq maillages candidats des rétroviseurs | 1,7858 m | 1,8263 m | -40,4 mm (-2,21 %) |
| Enveloppe totale incluant ces maillages de rétroviseurs | 2,0378 m | non directement comparable | — |
| Hauteur | 1,4129 m | 1,4148 m | -1,8 mm (-0,13 %) |
| Empattement, centres géométriques des pneus | 2,6961 m | 2,7203 m | -24,2 mm (-0,89 %) |
| Voie avant, centres géométriques des pneus | 1,5307 m | 1,5926 m | -61,9 mm (-3,88 %) |
| Voie arrière, centres géométriques des pneus | 1,5307 m | 1,6027 m | -72,0 mm (-4,50 %) |

Les cinq maillages exclus pour l'estimation de la largeur de carrosserie sont regroupés autour de la zone des rétroviseurs et couvrent les deux côtés du véhicule. Cette classification est une interprétation de leur position et de leurs noms/étendues, pas une nomenclature certifiée du créateur. La planche orthographique doit aussi être utilisée pour la vérification visuelle.

## Pneus et finition

Les maillages de pneus mesurent environ 0,6278 m de diamètre extérieur et 0,2259 m de largeur de section. La monte officielle de l'Elantra SE 2025 est 195/65 R15 (diamètre nominal théorique 0,6345 m et section nominale 0,195 m). La section du modèle correspond bien davantage à une monte de 225 mm, telle que 225/45 R17, proposée sur des finitions supérieures 2025. Cette ressemblance n'établit pas à elle seule la dimension exacte du pneu modélisé, mais constitue un indice fort que les roues du modèle ne reproduisent pas la monte SE.

## Référence constructeur

La fiche Hyundai USA de l'Elantra SE 2025 indique : empattement 107,1 in, longueur 184,1 in, largeur 71,9 in, hauteur 55,7 in, voie avant/arrière 62,7/63,1 in pour les roues de 15 in, et pneus 195/65 R15. Les valeurs métriques du tableau sont les conversions de ces valeurs impériales.

Source officielle : https://www.hyundaiusa.com/us/en/vehicles/2025-elantra/se

## Décision technique

**Statut : candidat visuel uniquement — non approuvé pour valider l'ajustement mécanique du robot ni comme géométrie exacte de la Hyundai Elantra SE 2025.**

Le modèle est une ressource utile pour les vues cinématiques et pour repérer la silhouette, les éléments de carrosserie et l'agencement visuel. Mais l'empattement, les voies et les pneus diffèrent suffisamment pour interdire son utilisation directe comme référence de dégagements, de positionnement des supports ou de dimensionnement du mécanisme de levage.

Pour les calculs de conception, conserver les dimensions constructeur SE 2025 comme enveloppe de référence. Tout dérivé ajusté devra être une nouvelle version clairement identifiée, et non une modification silencieuse du GLB téléchargé. Aucun commit ni push n'a été effectué.


## Reproduction de la voie par audit géométrique v2 — 2026-12-28

Le nouvel audit Blender à partir d'une scène vierge confirme les espacements des centres des boîtes englobantes des maillages pneus : 1,530690 m pour les deux paires d'essieux. Cette valeur reproduit le chiffre v1 ; elle n'est pas retirée. Une mesure distincte entre les origines des objets pneus est plus faible (1,486887 m) et ne doit pas être assimilée à la voie, car les origines ne coïncident pas avec les centres géométriques des maillages. Le diamètre moyen des boîtes pneus est de 627,779 mm et leur plus petite dimension moyenne de 225,898 mm. L'audit v2 et son manifeste détaillent les méthodes et limites : `docs/mechanical/elantra-2024-candidate-geometry-audit-v2.md` et `cad/reports/vehicle/elantra_2024_visual_candidate_geometry_audit_v2.json`. Le candidat demeure visuel seulement ; aucune approbation de fitment n'en découle.
