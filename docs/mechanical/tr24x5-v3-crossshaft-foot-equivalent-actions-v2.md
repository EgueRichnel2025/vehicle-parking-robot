# TR24x5 V3 — actions partielles aux pieds de l'arbre transversal (V2)

## Objet et correction de périmètre

Cette version remplace le premier calcul d'actions de pieds fondé sur l'écran simplifié V1 des engrenages. Elle reprend les 384 scénarios signés V4, puis développe les deux signes axiaux possibles du grand engrenage central : 768 variantes concurrentes. Le calcul est refait avec la géométrie de l'arbre transversal V3, et non avec l'ancien arbre monobloc étagé de l'étude de contrainte V4.

## Géométrie reprise

- Barre principale : Ø18 mm, de X=-478,25 à X=+38,25 mm, soit 516,5 mm.
- Quatre portées de palier Ø20 × 14 mm, centrées à X=-420, -250, -236 et -20 mm.
- Trois engrènements : X=-440, -220 et 0 mm.
- Pied central commun 7204 DB/O centré à X=-243 mm ; écartement entre les deux rangées : 14 mm.
- Deux pieds extérieurs NU204 flottants aux stations X=-420 et -20 mm.

## Méthode

Le modèle est une poutre Euler-Bernoulli à section variable : Ø18 sur la barre libre et Ø20 sur les quatre portées de palier. Les translations radiales sont bloquées aux quatre appuis et les rotations restent libres. Le module d'Young (210 GPa) et la masse volumique (7850 kg/m³) sont des valeurs génériques, sans nuance ni certificat retenu.

Dans le repère mécanique du module V3, l'arbre transversal suit X ; les efforts radiaux/tangentiels issus des scénarios V4 sont appliqués respectivement suivant Y et Z. L'axe Z est vertical dans le modèle CAO ; le poids propre de l'arbre est donc ajouté avec son signe négatif à la composante tangentielle Z, plutôt que traité comme un plan orthogonal artificiel.

Le pied central reçoit :

- la résultante des réactions radiales des appuis X=-250 et -236, réduite au centre X=-243 ;
- le couple créé par l'espacement de 14 mm entre les deux réactions ;
- l'effort axial total signé provenant du registre V4, sous l'hypothèse que le groupe 7204 DB/O assure la localisation axiale.

L'effort axial est conservé au niveau du pied commun. Aucune répartition entre les deux roulements 7204 n'est supposée. Les pieds extérieurs NU204 sont considérés flottants axialement selon le concept de roulement, sans force axiale attribuée.

## Enveloppes radiales calculées

Sur les 768 variantes :

| Pied | Résultante radiale minimale | Résultante radiale maximale |
|---|---:|---:|
| NU204 gauche | 29,15 N | 301,87 N |
| 7204 DB/O central commun | 96,42 N | 305,19 N |
| NU204 droite | 41,46 N | 332,11 N |

L'effort axial absolu au pied central varie de 11,32 à 89,83 N dans les scénarios V4. Le couple résultant de l'espacement des deux rangées varie de 1,219 à 7,630 N·m. Ces valeurs sont des enveloppes de scénarios, pas des charges de dimensionnement validées.

## Limites

- Les dentures ne sont pas modélisées ; contact, jeu, main de denture et lignes d'action restent à confirmer.
- Les répartitions de couple V4 sont issues d'un modèle statique réduit avec sensibilités de frottement, non de mesures.
- La rigidité, les jeux et les contacts des roulements/logements ne sont pas modélisés ; les appuis sont idéalisés.
- Les masses des engrenages, retenues, accouplements et logements sont omises.
- L'effort axial repose sur la fonction localisatrice prévue du groupe 7204 ; sa répartition entre rangées reste inconnue.
- Les moments dus au décalage entre l'axe de l'arbre et le plan réel de contact du pied sont omis ; seul le couple lié à l'écartement de 14 mm est inclus.
- Aucun assemblage, matériau certifié, précharge, contact ou dimensionnement de plaque n'est établi.

Le résultat est un ensemble d'actions partielles aux pieds, pas un torseur complet à six composantes. Il ne permet ni de dimensionner les assemblages ni d'autoriser la FEA de la plaque.
