# TR24×5 — Sélection préliminaire des roulements et interfaces d'arbres

**Statut : étude de sélection catalogue et CAO de packaging. Les références proposées sont identifiées dans les catalogues SKF, mais le calcul de durée de vie, l'intégration finale et la libération de fabrication ne sont pas achevés.**

## 1. Objet

Remplacer les enveloppes génériques de 20 × 47 × 14 mm par des références industrielles réelles et clarifier les fonctions de palier fixe et flottant. Le sous-ensemble concerne les deux vis TR24×5, l'arbre transversal de synchronisation et l'arbre d'entrée du renvoi central.

Les trois références SKF ci-dessous partagent l'enveloppe principale d'alésage 20 mm, diamètre extérieur 47 mm et largeur 14 mm. Les chemins de roulement et éléments roulants visibles dans Blender restent des représentations simplifiées ; ils ne remplacent pas les modèles STEP fournisseur.

## 2. Références catalogue étudiées

| Référence SKF | Famille / fonction | d × D × B | Contact | C dynamique | C₀ statique |
|---|---|---:|---:|---:|---:|
| 7204 BEGAP | Roulement à billes à contact oblique, palier fixe | 20 × 47 × 14 mm | 40° | 14,3 kN | 8,15 kN |
| NU 204 ECP | Roulement à rouleaux cylindriques, palier radial flottant | 20 × 47 × 14 mm | — | 28,5 kN | 22,0 kN |
| 6204 | Roulement rigide à billes, palier de positionnement | 20 × 47 × 14 mm | — | 13,5 kN | 6,55 kN |

Sources fabricants :
- 7204 BEGAP : https://www.skf.com/group/products/rolling-bearings/ball-bearings/angular-contact-ball-bearings/single-row-angular-contact-ball-bearings/productid-7204%20BEGAP?failover=true
- NU 204 ECP : https://www.skf.com/uk/products/rolling-bearings/roller-bearings/cylindrical-roller-bearings/single-row-cylindrical-roller-bearings/productid-NU%20204%20ECP
- 6204 : https://www.skf.com/hr/products/rolling-bearings/ball-bearings/deep-groove-ball-bearings/productid-6204

C et C₀ sont les capacités de base publiées par le fabricant. Elles ne constituent pas, à elles seules, une vérification de charge admissible, un coefficient de sécurité ou une durée de vie calculée.

## 3. Architecture fixe / flottante retenue pour le packaging

### 3.1 Chacune des deux vis TR24×5

À l'extrémité côté renvoi conique :
- deux 7204 BEGAP adjacents ;
- montage dos-à-dos, arrangement DB/O ;
- contact oblique 40° ;
- logement cartouche commun, épaulements, entretoise, rondelle frein et écrou de retenue représentés ;
- centres CAO à Y = -326 et -312 mm, soit 14 mm d'entraxe entre les deux roulements adjacents.

À l'extrémité opposée :
- un NU 204 ECP ;
- reprise des efforts radiaux ;
- déplacement axial interne permis dans les deux sens, avec une valeur admissible publiée s ≤ 1 mm ;
- le NU n'est pas désigné pour reprendre la poussée axiale du mécanisme.

Le couple de roulements 7204 est choisi parce qu'un roulement à contact oblique simple ne reprend la poussée axiale que dans un sens. Un couple DB/O peut reprendre les efforts axiaux dans les deux sens, un roulement travaillant par sens, et fournit un appui plus rigide aux moments. La version 7204 BEGAP est universellement appariable et sa condition publiée indique une légère précharge. L'obtention effective de la précharge dépend toutefois du montage réel, de l'ordre, des faces de contact et de la confirmation fournisseur.

### 3.2 Arbre transversal

- Au centre, près du renvoi moteur : deux 7204 BEGAP adjacents, DB/O, centres CAO X = -250 et -236 mm.
- Près du renvoi de sortie gauche : un NU 204 ECP, centre X = -420 mm.
- Près du renvoi de sortie droit : un NU 204 ECP, centre X = -20 mm.

Cette architecture fait du support central le point de localisation axiale et laisse les deux supports extérieurs radiaux flotter axialement. Les charges axiales réelles des trois engrènements coniques ne sont pas encore calculées ; il faudra confirmer que le couple central suffit à reprendre leur résultante dans tous les sens de fonctionnement.

### 3.3 Arbre d'entrée du motoréducteur

Le modèle représente un 6204 comme palier de positionnement et un NU 204 ECP comme palier flottant. Cette disposition est provisoire : un motoréducteur commercial peut déjà intégrer ses propres roulements et son propre montage fixe/flottant. Il faudra remplacer cette hypothèse par la documentation du motoréducteur réellement choisi, ou supprimer ces appuis si le fournisseur reprend déjà les efforts.

## 4. Nomenclature préliminaire

| Référence | Quantité | Emplacement / rôle |
|---|---:|---|
| SKF 7204 BEGAP | 6 | Trois paires DB/O : deux vis + une paire centrale sur l'arbre transversal |
| SKF NU 204 ECP | 5 | Flottants radiaux : deux vis + deux extrémités transversales + arbre d'entrée |
| SKF 6204 | 1 | Positionnement de l'arbre d'entrée (à confirmer avec le motoréducteur) |
| **Total** | **12** | Tous les composants du sous-ensemble étudié |

Le fichier bearing_bom.csv dans le dossier CAO reprend les quantités et les fonctions sous forme exploitable.

## 5. Interfaces d'arbre et de logement

### 5.1 7204 BEGAP

Données d'interface SKF à respecter au dessin :
- épaulement d'arbre : diamètre minimal dₐ = 25,6 mm ;
- épaulement de logement Dₐ ≤ 41,4 mm ;
- autre épaulement de logement Dᵦ ≤ 42,8 mm ;
- rayon de raccordement rₐ ≤ 1,0 mm et rᵦ ≤ 0,6 mm.

La paire DB/O doit être montée immédiatement adjacente et orientée correctement. La précharge légère annoncée par SKF ne doit pas être recréée par serrage arbitraire de l'écrou. Les faces d'épaulement, les largeurs, l'ajustement et les couvercles de logement doivent être contrôlés pour éviter une précharge excessive ou une perte de contact.

### 5.2 NU 204 ECP

Données d'interface SKF :
- diamètre de la chemise/entretoise de contact : 24,0 à 25,4 mm ;
- épaulement d'arbre d_b ≥ 28 mm ;
- épaulement de logement Dₐ ≤ 41,7 mm ;
- rₐ ≤ 1,0 mm et rᵦ ≤ 0,6 mm ;
- déplacement axial interne admissible s ≤ 1 mm.

Le modèle montre un épaulement Ø28 et des bagues/entretoises OD25. Le montage flottant ne signifie pas que le roulement doit être libre dans son logement : la bague extérieure doit être correctement retenue radialement dans le carter tandis que le mouvement axial se produit à l'intérieur du NU. L'ajustement de la bague intérieure, la retenue de cette bague sur l'arbre, la retenue de la bague extérieure et les tolérances doivent être définis ensemble.

Sensibilité thermique illustrative : pour une longueur d'acier de 620 mm, un coefficient de dilatation supposé de 12 × 10⁻⁶/K et un écart de température de 50 K, ΔL ≈ 0,372 mm. Cette valeur est inférieure à 1 mm, mais elle ne valide pas le montage : les températures, gradients, longueurs libres et dilatations réelles sont inconnus.

### 5.3 6204

Le 6204 est un roulement rigide à billes standard de 20 × 47 × 14 mm, apte à reprendre des charges radiales et des charges axiales modérées dans les deux sens. La fiche catalogue donne dₐ ≥ 25,6 mm, Dₐ ≤ 41,4 mm et rₐ ≤ 1 mm. La variante représentée est ouverte ; la graisse, l'étanchéité et l'environnement doivent être précisés avant commande.

## 6. Première mise en regard avec les efforts connus

Le dimensionnement provisoire du mécanisme donne une force horizontale par cale de 1 403,865 N. Elle est utilisée ici comme ordre de grandeur de poussée axiale transmise par une vis. Ce n'est pas une mesure et ce n'est pas encore la charge équivalente dynamique ou statique du roulement.

Le calcul de roulement doit encore intégrer :
1. les efforts radiaux et axiaux générés par les vraies dentures coniques, dans chaque sens de couple ;
2. la répartition entre les deux 7204, la précharge et la raideur du carter ;
3. le spectre de charge, le nombre de cycles, les phases d'arrêt, la vitesse réelle et les chocs ;
4. la contamination, la lubrification, les températures et les ajustements.

Aucune durée de vie L10 ni aucun coefficient de sécurité statique n'est donc donné à ce stade. La charge axiale de 1,404 kN ne doit pas être comparée seule à C ou C₀ pour conclure à la validation d'un roulement.

## 7. Modèle et fichiers sur le PC

Dossier :
cad/assemblies/vehicle-robot/tr24x5_shaft_bearing_detail_v1/

- tr24x5_shaft_bearing_detail_v1.blend : scène Blender modifiable.
- tr24x5_shaft_bearing_detail_v1.glb : export glTF.
- tr24x5_shaft_bearing_detail_v1.json : géométrie, sélection et limites.
- bearing_bom.csv : nomenclature préliminaire.
- renders/isometric.png, renders/top.png, renders/drive_end_detail.png, renders/central_input_detail.png.

Script de génération :
cad/robot/builders/build_tr24x5_shaft_bearing_detail_v1.py

## 8. Travaux restant avant sélection définitive

1. Obtenir les modèles STEP et fiches de montage SKF correspondant aux variantes exactement commandables.
2. Faire valider par SKF/distributeur la constitution des trois paires 7204 BEGAP, la condition de précharge, les butées et le couple de serrage des écrous.
3. Définir les ajustements arbre/logement selon les charges tournantes, les charges fixes et les matériaux des carters.
4. Concevoir les carters en deux parties, les épaulements, couvercles, joints et canaux de lubrification.
5. Recalculer les efforts dentaires et établir les charges Fr/Fa dans chaque roulement.
6. Effectuer le calcul de durée de vie ISO 281 / méthode SKF, le contrôle statique, le contrôle thermique et le contrôle de lubrification.
7. Vérifier la flexion de l'arbre transversal, l'alignement des trois engrènements et la déformation des supports.
8. Revoir l'arbre d'entrée avec le modèle du motoréducteur retenu.

## 9. Limites

Les références sont des candidats catalogue correspondant aux dimensions principales, pas une autorisation d'achat ou de fabrication. Les internes de roulement sont simplifiés dans le modèle ; aucune STEP fabricant n'a été intégrée. Les logements, pieds, platine et épaulements sont des propositions de packaging, pas des pièces calculées. Aucun calcul ISO 281 complet, calcul statique complet, calcul par éléments finis, essai physique ou validation de levage n'est effectué. Aucun levage réel de véhicule n'est autorisé par cette étude.

## Mise à jour — cohérence avec la cassette cinématique

Le modèle de détails d'arbres conserve désormais une vis de noyau de 620 mm, une paire 7204 BEGAP centrée à Y = −319 mm et un NU 204 ECP à Y = +240 mm. L'ancienne scène de cassette animée représente encore une vis de 520 mm avec deux blocs de palier génériques à ±240 mm ; elle n'est pas géométriquement compatible avec cette implantation fixe. La course d'écrou extraite de l'animation a été confrontée à la longueur filetée de 460 mm, sans conclure à une longueur d'engagement réelle. La géométrie complète doit être réunie dans une nouvelle version de l'assemblage avant validation de packaging. Voir `tr24x5-nut-travel-buckling-sweep-v1.md`.
