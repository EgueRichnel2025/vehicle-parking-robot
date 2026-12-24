# TR24x5 V3 — audit géométrique des pieds de paliers (repères corrigés)

## Pourquoi une V2

La première extraction V1 avait lu les coordonnées GLB comme si elles étaient déjà exprimées dans le repère mécanique du module. Ce n'était pas le cas : l'export applique une rotation d'axes. Les dimensions et centres « module » publiés dans V1 étaient donc mal orientés. **V2 remplace V1 pour toute utilisation géométrique.**

La transformation d'export a été retrouvée à partir du maillage de la plaque et vérifiée par comparaison avec les limites de plaque enregistrées dans les métadonnées du module :

- X_module = X_glb
- Y_module = -Z_glb
- Z_module = Y_glb

Après transformation, les bornes de la plaque coïncident avec les bornes CAO attendues :
- X : -560 à 120 mm
- Y : -495 à 295 mm
- Z : -52 à -32 mm

Le contrôle des six limites est passé avec une tolérance de 0,01 mm.

## Géométrie des neuf pieds répertoriés

Les centres ci-dessous sont exprimés dans le repère mécanique du module. Les dimensions sont les dimensions d'enveloppe des maillages, pas des surfaces de contact qualifiées.

| Pied | Centre module (X, Y, Z) mm | Enveloppe module (X × Y × Z) mm |
|---|---:|---:|
| Palier fixe central arbre transversal | (-243, -263, -25) | 44 × 78 × 14 |
| Palier flottant gauche arbre transversal | (-420, -263, -25) | 26 × 78 × 14 |
| Palier flottant droit arbre transversal | (-20, -263, -25) | 26 × 78 × 14 |
| Palier d'entrée 6204 | (-220, -366, -25) | 78 × 26 × 14 |
| Palier d'entrée NU204 | (-220, -312, -25) | 78 × 26 × 14 |
| Paire fixe vis 1 | (-440, -319, -25) | 78 × 44 × 14 |
| Palier flottant vis 1 | (-440, 240, -25) | 78 × 26 × 14 |
| Paire fixe vis 2 | (0, -319, -25) | 78 × 44 × 14 |
| Palier flottant vis 2 | (0, 240, -25) | 78 × 26 × 14 |

Les neuf pieds ont une épaisseur d'enveloppe de 14 mm. Leur face inférieure nominale est à Z = -32 mm, en contact géométrique avec le dessus de la plaque. La transformation vers le repère du portique et les centres de chaque objet sont conservés dans le JSON associé.

## Objets de fixation visuels

L'export contient 18 objets séparés nommés comme boulons de pied, deux par pied. Chaque maillage a une enveloppe locale de 6 × 6 × 6 mm. Les centres et marges d'enveloppe visuelles au périmètre des pieds sont consignés dans le résultat.

Ces marges ne sont pas des distances au bord de trous : aucune géométrie de trou n'a été vérifiée. Les objets ne sont pas désignés comme M6. Ils ne définissent ni grade, ni longueur d'engagement, ni écrou, rondelle, précharge ou couple de serrage.

Un objet supplémentaire « Hydraulic absorber | fixed mounting foot » est présent dans le GLB mais n'appartient pas à la liste des neuf pieds de paliers. Il est explicitement exclu de ce registre.

## Décision

L'audit des coordonnées et enveloppes graphiques est maintenant cohérent avec les métadonnées mécaniques du module. Il ne définit toujours pas une liaison structurale. La FEA locale de la plaque reste bloquée tant que les trous, fixations réelles, matériaux et torseurs d'interface ne sont pas définis.
