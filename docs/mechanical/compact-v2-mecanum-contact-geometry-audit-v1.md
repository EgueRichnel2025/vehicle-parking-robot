<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Compact V2 — audit radial de contact de la roue Mecanum V1

**Statut :** `BLOCKED_SIDE_PLATE_RIM_EXCEEDS_ROLLER_TREAD_ENVELOPE`  
**Périmètre :** compatibilité radiale entre l'enveloppe des galets et les deux flasques circulaires du candidat Mecanum à neuf galets. Cet audit ne valide pas les efforts, les matériaux ou le contact physique.

## Source dimensionnelle partagée

Les dimensions du constructeur CAO sont centralisées dans
`src/mobility/compact_v2_mecanum_geometry.py` et importées par le constructeur
de la scène Mecanum ainsi que par le modèle de traction.

| Élément | Rayon | Diamètre | Rôle |
|---|---:|---:|---|
| Enveloppe du profil extérieur des galets | 44,2 mm | 88,4 mm | Surface de roulement théorique |
| Flasque annulaire latérale | 47,0 mm | 94,0 mm | Retenue/structure latérale proxy |
| Dépassement radial de flasque | **2,8 mm** | **5,6 mm** | Incompatibilité à résoudre |

Le rayon de 44,2 mm est calculé avec un rayon de galet de 9 mm et une ligne
centrale de galet à 35,2 mm. Il est conservé dans la cinématique comme paramètre
conditionnel de scénario ; il n'est pas une mesure validée du rayon roulant
réel de l'assemblage complet.

## Constat

Les flasques sont modélisées comme des anneaux complets de rayon extérieur
47 mm. Leur bord circulaire dépasse donc l'enveloppe extérieure des galets de
2,8 mm. En l'absence de relief ou d'une autre disposition empêchant ce bord
d'atteindre le plancher, la flasque peut entrer en contact avec le sol avant
les galets. Le candidat n'établit alors pas que les galets sont les surfaces
porteuses de roulement.

Le précédent validateur contrôlait la topologie manifold, les intersections
entre composants et le ligament autour des trous d'axes. Il ne confrontait pas
l'enveloppe radiale au plan de sol. Son rapport de réussite n'est pas remis en
cause pour ses contrôles spécifiques, mais il ne couvrait pas cette condition.

## Sensibilité du diamètre de flasque et des trous d'axes

Le validateur CAO indépendant rapporte un ligament minimal actuel de
`3,28959 mm` entre le bord extérieur du flasque et les trous d'axes de `Ø3,2 mm`.
Le calcul partagé reconstruit les centres de trous avec la même géométrie
inclinée et retrouve ce résultat à moins de `0,00001 mm`.

Réduire le rayon du flasque sous celui des galets ne suffit pas avec les axes
à leur position actuelle. En conservant les centres de trous et le rayon de
perçage de `1,6 mm`, les sensibilités suivantes apparaissent :

| Dégagement radial supposé sous les galets | Ø extérieur du flasque | Ligament avec axes actuels | Déplacement radial intérieur requis pour retrouver 3 mm |
|---:|---:|---:|---:|
| 0,5 mm | 87,4 mm | −0,010 mm | 3,010 mm |
| 1,0 mm | 86,4 mm | −0,510 mm | 3,510 mm |
| 1,5 mm | 85,4 mm | −1,010 mm | 4,010 mm |
| 2,0 mm | 84,4 mm | −1,510 mm | 4,510 mm |

Le ligament négatif signifie que le trou dépasse le bord théorique du flasque ;
ce n'est pas un simple manque de marge. Ces déplacements sont des minima
purement géométriques pour retrouver le seuil de dépistage de 3 mm. Ils ne
constituent pas des déplacements d'axes retenus, et le seuil de 3 mm n'est pas
un critère de résistance mécanique.

La correction devra donc traiter ensemble le diamètre du flasque et la
position/orientation des axes de galets, ou revoir le profil de galet et
l'enveloppe complète. Une réduction isolée du diamètre de flasque casse la
marge de ligament actuelle.

## Décision d'ingénierie

Ne pas modifier le rayon cinématique à 47 mm : ce nombre décrit les flasques,
pas la bande de roulement des galets. Conserver 44,2 mm uniquement comme
paramètre de modèle conditionnel. Le système doit rester bloqué pour toute
interprétation de contact au sol tant que le bord des flasques n'est pas mis
hors contact avec un dégagement opérationnel vérifié, ou que la géométrie des
galets et l'ensemble de la roue n'ont pas été redimensionnés.

Après correction, les contrôles à répéter comprennent au minimum :

- contact géométrique des galets avec un plan de sol et absence de contact des
  flasques dans l'orientation nominale ;
- enveloppe radiale en rotation sur les neuf positions de galet ;
- largeur complète, axes, flasques, moyeu et dégagements de châssis ;
- cohérence du rayon roulant utilisé dans la cinématique, la traction et la
  conversion couple/vitesse ;
- répartition des charges et efforts de contact sur les galets et leurs axes.

Aucun mouvement chargé, levage, fabrication ou mise en service n'est autorisé
par cet audit.

## Reproduction

```bash
python3 simulation/experiments/mobility/audit_compact_v2_mecanum_contact_geometry_v1.py
python3 -m pytest -q tests/test_compact_v2_mecanum_contact_geometry.py
```

Le rapport est écrit dans
`simulation/results/compact_v2_mecanum_contact_geometry_v1.json`. Le script
retourne le code de sortie `2` lorsque le contrôle est bloqué, afin de rendre
le verrou visible dans les automatisations.
