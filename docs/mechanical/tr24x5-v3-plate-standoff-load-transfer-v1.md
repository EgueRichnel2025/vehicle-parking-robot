# TR24x5 V3 — audit géométrique et transfert partiel vers plaque/entretoises

## Objet

Cet audit constitue l'étape suivante après le jeu de 768 scénarios concurrents couvrant les neuf pieds de paliers. Il vérifie la continuité géométrique de la chaîne :

**pied de palier → face supérieure de la plaque → face supérieure d'entretoise → longeron du portique.**

Il transporte aussi les actions partielles au centre de chaque zone de contact supérieure de la plaque. Il ne calcule pas les réactions des quatre entretoises ni la pression de contact.

## Résultat géométrique

### Neuf pieds de paliers vers la plaque

Les neuf enveloppes de pieds :

- sont entièrement dans le contour en plan de la plaque ;
- ont leur face inférieure à Z=96 mm, exactement sur la face supérieure de la plaque ;
- n'intersectent pas en plan la découpe locale du réducteur ;
- conservent une marge positive au contour extérieur de la plaque.

| Pied | Centre portail (X,Y) mm | Dimensions XY portail (mm) | Marge minimale au bord de plaque |
|---|---:|---:|---:|
| Vis 1 — 7204 DB/O | (219, -220) | 44 × 78 | 81 mm |
| Vis 1 — NU204 | (-340, -220) | 26 × 78 | 42 mm |
| Vis 2 — 7204 DB/O | (219, 220) | 44 × 78 | 81 mm |
| Vis 2 — NU204 | (-340, 220) | 26 × 78 | 42 mm |
| Arbre transversal — NU204 gauche | (163, -200) | 78 × 26 | 127 mm |
| Arbre transversal — 7204 DB/O | (163, -23) | 78 × 44 | 193 mm |
| Arbre transversal — NU204 droite | (163, 200) | 78 × 26 | 127 mm |
| Moteur — 6204 | (266, 0) | 26 × 78 | 116 mm |
| Moteur — NU204 | (212, 0) | 26 × 78 | 170 mm |

Le pied du 6204 moteur est le plus proche de la découpe : son enveloppe reste à **15 mm** de la limite de la découpe, sans recouvrement en plan. Les autres pieds ont une marge supérieure. La découpe laisse une épaisseur locale nominale de 13,9 mm ; aucune vérification de contrainte n'est réalisée ici.

### Quatre entretoises vers plaque et longerons

Les quatre entretoises ont une enveloppe 42 × 42 × 16 mm :

- leur face supérieure est à Z=76 mm, contre la face inférieure de la plaque à Z=76 mm ;
- leur face inférieure est à Z=60 mm ;
- leurs empreintes sont entièrement dans la zone supérieure des longerons visuels centrés en Y=±300 mm ;
- leur marge latérale dans la largeur d'enveloppe de 80 mm du longeron est de 19 mm de chaque côté ;
- leur marge minimale au bord de la plaque est également de 19 mm.

Le longeron est représenté par un proxy de 1000 × 80 × 50 mm centré à Z=35 mm, donc avec une face supérieure à Z=60 mm. Ce proxy est explicitement une enveloppe visuelle, pas une section acier sélectionnée ni caractérisée.

### Chaîne de contact confirmée géométriquement

| Interface | Plan de contact | Écart géométrique |
|---|---:|---:|
| Pieds de paliers → plaque | Z=96 mm | 0 mm pour les 9 pieds |
| Entretoises → dessous plaque | Z=76 mm | 0 mm pour les 4 entretoises |
| Entretoises → dessus longerons proxy | Z=60 mm | 0 mm pour les 4 entretoises |

Cela confirme seulement que les enveloppes se touchent dans le modèle. Cela ne prouve ni collage, ni boulonnage, ni soudage, ni capacité à transmettre traction, cisaillement ou moment.

## Position des empreintes des pieds par rapport aux quatre entretoises

Les centres des quatre entretoises définissent le rectangle de support géométrique X=±355 mm, Y=±300 mm. Les neuf enveloppes de pieds restent dans ce rectangle, mais les deux pieds flottants NU204 des vis sont les plus proches de sa limite : leur marge minimale à la ligne des centres de support est de **2 mm**.

Aucune empreinte de pied ne recouvre en plan une empreinte d'entretoise. La distance minimale entre deux empreintes est de **20 mm**, entre chaque pied NU204 flottant de vis et l'entretoise du même côté. Les autres distances sont supérieures. Cette observation est utile pour localiser les zones de plaque qui relient les empreintes, mais ne constitue pas un calcul de flexion ni de pression.

## Transport des actions partielles vers le dessus de plaque

Le repère module est converti vers le repère portail par la rotation à 90° déjà enregistrée :

- `Fx_portal = -Fy_module` ;
- `Fy_portal = Fx_module` ;
- `Fz_portal = Fz_module`.

Les moments sont tournés avec la même matrice. Pour exprimer le torseur au centre de la face de contact supérieure, le point de référence est déplacé du centre de pied Z=103 mm vers Z=96 mm : `r=(0,0,-7 mm)` et `M_contact=M_pied+r×F`.

Le CSV contient 6 912 lignes (768 scénarios × 9 pieds). Le JSON conserve les 768 ensembles de neuf actions transformées. Les composantes non connues restent `null`. Sur les neuf interfaces, seules les actions du groupe central 7204 de l'arbre transversal et du 6204 moteur ont trois composantes de force numériquement renseignées dans les 768 variantes ; elles restent néanmoins conditionnelles à leur chemin de retenue. Aucun des neuf pieds ne possède un torseur complet à six composantes dans les scénarios. Les efforts axiaux conditionnels ou non signés sont conservés séparément et ne sont pas ajoutés arbitrairement au vecteur principal.

Ce transport de torseur est une équivalence rigide au point de référence. Il ne représente pas la pression réelle sur la semelle, la flexion locale de la plaque, l'effort dans chaque boulon, ni la séparation ou le glissement d'un contact.

## Pourquoi les réactions des entretoises restent inconnues

La géométrie seule ne permet pas de répartir les charges de la plaque sur les quatre entretoises. Le calcul exige au minimum :

1. la méthode de liaison réelle de chacun des neuf pieds à la plaque et ses surfaces de contact ;
2. les matériaux et rigidités réels de la plaque, des pieds, des entretoises et du portique ;
3. les boulons/soudures, coordonnées, précharges, frottement et tolérances des 8 liaisons d'entretoise ;
4. la vraie section des longerons, leurs jonctions et conditions d'appui ;
5. la plaque complète, avec relief, perçages, rayons et composants attachés ;
6. les raideurs des contacts, connecteurs et supports, avec glissement/séparation si applicables ;
7. un cas concurrent gouvernant approuvé et les facteurs de service/dynamique/fatigue associés.

Un partage égal entre quatre entretoises, ou une distribution à partir des seules distances aux supports, serait une hypothèse arbitraire. Il n'est donc pas calculé.

## Décision

- Chaîne de contact géométrique : **confirmée**.
- Actions partielles transférées aux centres de contact supérieur : **documentées pour 768 scénarios**.
- Pression de contact et contraintes locales de plaque : **non calculées**.
- Réactions des quatre entretoises : **non calculées**.
- Dimensionnement de la plaque/entretoises/liaisons et FEA : **non autorisés**.

L'assemblage reste un concept de packaging et non un portique qualifié pour le levage d'un véhicule.
