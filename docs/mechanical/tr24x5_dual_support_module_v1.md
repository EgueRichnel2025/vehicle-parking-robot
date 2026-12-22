# Module double de levage d'une roue — TR24×5 — V1

Date : 20 décembre 2026.

Statut : **assemblage CAO paramétrique animé et étude de packaging cinématique. Ce livrable n'est ni une conception de fabrication, ni un calcul de résistance, ni une simulation dynamique de contact, ni une qualification de sécurité.**

## 1. Objectif

Cette étape assemble deux cassettes de levage indépendantes et symétriques autour d'un seul pneu de référence. Chaque côté reprend le principe de la cassette TR24×5 précédente : bras de support, chariot vertical, trois rouleaux, cale de 8°, vis de levage, crémaillère/cliquet illustratifs, absorbeur et butées.

Le module contient donc deux bras opposés, deux cassettes, six rouleaux segmentés, deux ensembles de retenue et une structure de liaison. Il s'agit d'un module pour **une roue**, pas d'un robot complet ni des deux robots sous le véhicule.

## 2. Correction du repère pneu/rouleaux

L'inspection du premier assemblage a mis en évidence une erreur de repère dans le constructeur de la cassette simple : le pneu était placé à x = −220 mm, alors que la position du rouleau était utilisée comme si le centre du pneu se trouvait à x = 0 mm. Cela produisait un décalage artificiel.

La correction exprime maintenant la position du rouleau dans le repère de la cassette :

    x_rouleau = 220 × (R + r) / R - 220

Avec R = 317,25 mm et r = 15 mm :

| Paramètre | Valeur |
|---|---:|
| Centre du pneu, X | −220,000 mm |
| Distance radiale horizontale pneu/rouleau | 230,402 mm |
| Centre du rouleau droit, X | +10,402 mm |
| Centre du rouleau gauche, X | −450,402 mm |
| Centre du rouleau, Z | 77,865 mm |
| Distance entre centres pneu/rouleau | 332,250 mm |
| Rayon pneu + rayon rouleau | 332,250 mm |
| Jeu géométrique idéal calculé | 0,000 mm |

La symétrie est construite par réflexion autour du plan X = −220 mm. Trois segments de 65 mm sont répartis sur la largeur de pneu de 195 mm, aux positions Y = −65, 0 et +65 mm.

Le contrôle jeu = 0 mm signifie uniquement que deux cylindres rigides idéaux sont tangents selon la géométrie retenue. Il ne prouve pas la qualité du contact réel : profil de bande de roulement, déformation du pneu, pression locale, tolérances et partage de charge ne sont pas modélisés.

## 3. Architecture du module double

| Élément | Quantité dans cette scène |
|---|---:|
| Pneu de référence | 1 |
| Bras de support opposés | 2 |
| Cassettes de levage indépendantes | 2 |
| Rouleaux segmentés | 6 |
| Vis TR24×5 conceptuelles | 2 |
| Ensembles crémaillère/cliquet | 2 |
| Ensembles absorbeur/butées | 2 |
| Traverses communes de liaison | 2 |
| Arbre transversal de synchronisation | 1 |
| Enveloppes de renvoi d'angle | 2 |
| Enveloppe moteur/réducteur centrale | 1 |

Les deux vis sont représentées avec leurs axes parallèles à Y, espacés de 440 mm suivant X. Un arbre transversal schématique relie leurs enveloppes de renvoi d'angle. Une enveloppe centrale moteur/réducteur est ajoutée pour rendre l'architecture intelligible.

Ce train de synchronisation reste un **schéma de packaging**. Le rapport de transmission n'est pas défini. Les dentures, le rendement, le jeu, la torsion de l'arbre, les paliers, les accouplements, l'alignement, les fixations et les efforts de réaction ne sont pas calculés. L'arbre n'est pas une preuve que les deux côtés resteront synchronisés sous une charge dissymétrique ou en cas de blocage d'un côté.

## 4. Cinématique représentée

Les paramètres de cale repris du modèle précédent restent :

| Paramètre | Valeur |
|---|---:|
| Angle de cale | 8° |
| Levée verticale nominale | 40 mm |
| Course horizontale de cale | 284,615 mm |
| Avance de la vis | 5 mm/tr |
| Rotation théorique sur la course | 56,923 tours |

Les deux chariots suivent la même séquence prescrite : rétracté, levage complet, prise illustrative des cliquets, compression des absorbeurs, puis maintien sur butées positives. Les mouvements sont imposés par des images clés Blender ; ils ne sont pas calculés à partir des efforts dans l'arbre, des engrenages ou des contacts.

La séquence de retenue conserve les hypothèses exploratoires précédentes (pas de crémaillère illustratif de 8 mm, jeu additionnel de 0,25 mm et course d'absorbeur de 20 mm). Ces valeurs ne sont ni retenues industriellement ni validées par des essais.

## 5. Fichiers livrés

Dossier :

    cad/assemblies/vehicle-robot/tr24x5_dual_support_module_v1/

- tr24x5_dual_support_module_v1.blend : scène Blender modifiable.
- tr24x5_dual_support_module_v1.glb : export GLB pour inspection.
- tr24x5_dual_support_module_v1.mp4 : animation H.264, 120 images, 24 images/s, 5 secondes.
- tr24x5_dual_support_module_v1.json : paramètres, quantités, contrôle de contact idéal et limites.
- states/ : cinq vues d'étapes.

Constructeur :

    cad/robot/builders/build_tr24x5_dual_support_module_v1.py

Le constructeur réutilise le modèle de cassette précédent :

    cad/robot/builders/build_tr24x5_lift_safety_integration_v1.py

Le repère de contact rouleau/pneu a été corrigé dans ce dernier.

## 6. Vérifications effectuées

- Compilation Python des deux constructeurs.
- Construction de la scène Blender et export GLB.
- Rendu des 120 images et encodage H.264.
- Contrôle numérique de la tangence cylindrique et de la symétrie.
- Contrôle du nombre de composants dans les métadonnées.
- Le test vidéo doit retrouver 120 images à 24 images/s et une durée de 5 secondes.

## 7. Limites et travaux encore nécessaires

- Le pneu est rigide et cylindrique ; ni sa carcasse ni sa bande de roulement réelle ne sont modélisées.
- Le contact rouleau/pneu est géométrique, sans pression de contact ni déformation.
- Le partage de charge entre les deux bras n'est pas supposé égal et n'est pas calculé.
- Les dentures, le rapport du train de synchronisation, la torsion de l'arbre, les paliers et le dimensionnement du moteur restent ouverts.
- Les crémaillères, cliquets, axes, ressorts, absorbeurs, butées et ancrages ne sont pas dimensionnés.
- Les soudures, boulons, goupilles, fatigue, flambement, matage, tolérances, matériaux et procédés ne sont pas étudiés.
- Aucune simulation dynamique de contact, aucun modèle de suspension/pneu, aucun roulis du châssis et aucune irrégularité du sol ne sont pris en compte.
- Aucune analyse par éléments finis ni aucun essai physique n'a été réalisé.

**Conclusion :** cette version ferme la première boucle d'assemblage d'un module roue à deux appuis et met en évidence l'architecture de synchronisation. Elle fournit une base visuelle et paramétrique pour les prochains calculs. Elle ne démontre pas que le module peut soulever, retenir ou déplacer un véhicule réel. Aucun levage réel n'est autorisé sur la base de cette maquette.
