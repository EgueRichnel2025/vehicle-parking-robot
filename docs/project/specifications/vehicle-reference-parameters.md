<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Paramètres du véhicule de référence — registre provisoire

- Statut : candidats comparés, aucun véhicule définitivement retenu.
- Unité de travail CAO prévue : millimètre (mm), kilogramme (kg).
- Règle : ne pas utiliser les valeurs d'un modèle, d'une finition ou d'un marché différents dans un même jeu de paramètres.

## Candidat provisoire : Hyundai Elantra SE 2025 (États-Unis)

| Paramètre | Valeur | Statut |
|---|---:|---|
| Longueur hors tout | 4 676 mm | Publié, conversion depuis 184,1 in |
| Largeur hors tout | 1 826 mm | Publié, conversion depuis 71,9 in |
| Hauteur hors tout | 1 415 mm | Publié, conversion depuis 55,7 in |
| Empattement | 2 720 mm | Publié, conversion depuis 107,1 in |
| Garde au sol minimale | 140 mm | Publié, conversion depuis 5,5 in ; conditions à confirmer |
| Voie avant | 1 593 mm | Publié pour roues de 15 pouces |
| Voie arrière | 1 603 mm | Publié pour roues de 15 pouces |
| Pneus | 195/65 R15 | Publié pour version de base |
| Masse à vide | 1 236 à 1 301 kg | Plage publiée sur la gamme ; masse exacte SE à confirmer |
| Hauteur libre continue sous caisse | À déterminer | Non déductible de la seule garde au sol |
| Position des points bas du soubassement | À déterminer | Recherche documentaire nécessaire |
| Position des points de levage | À déterminer | À relever dans la documentation constructeur |

## Règles de conversion et de validation

- 1 pouce = 25,4 mm.
- 1 livre (lb) = 0,45359237 kg.
- Le diamètre théorique d'un pneu 195/65 R15 est d'environ 634,5 mm. Il s'agit d'une valeur géométrique nominale calculée à partir de la dimension inscrite, pas d'une mesure réelle du pneu monté.
- La garde au sol ne représente pas un plan horizontal libre sous toute la voiture.
- Avant le modèle CAO final, chaque paramètre doit être associé à une source, une finition, un marché et une condition de mesure.

## Source provisoire

- Hyundai USA — Elantra 2025 : https://www.hyundaiusa.com/us/en/vehicles/2025-elantra
- Hyundai USA — Elantra SE 2025 : https://www.hyundaiusa.com/us/en/vehicles/2025-elantra/se
- Hyundai USA — comparaison des finitions : https://www.hyundaiusa.com/us/en/vehicles/2025-elantra/compare-specs

Les paramètres ci-dessus sont provisoires tant que le véhicule n'a pas été confirmé.

## Géométrie nominale du pneu — calcul provisoire

Pour la monte 195/65 R15 indiquée pour la version de base candidate :

- largeur nominale de section : 195 mm ;
- rapport de hauteur : 65 % ;
- diamètre nominal de jante : 15 × 25,4 = 381 mm ;
- hauteur nominale d'un flanc : 195 × 0,65 = 126,75 mm ;
- diamètre extérieur théorique : 381 + 2 × 126,75 = **634,5 mm** ;
- rayon théorique : **317,25 mm**.

Ces valeurs sont calculées à partir du marquage de dimension du pneu. Elles ne remplacent pas la fiche dimensionnelle du fabricant du pneu monté et ne tiennent pas compte de l'écrasement dû à la charge, de la pression, de l'usure ni des tolérances.

Avant de figer la CAO du dispositif de prise en charge, il faudra sélectionner une référence de pneu précise ou définir une plage de dimensions à couvrir.

## Vérification complémentaire dans le manuel propriétaire 2025

Le tableau « Dimensions » du manuel propriétaire (page imprimée 10-2) indique :
- longueur : 4 710 mm ;
- largeur : 1 825 mm ;
- hauteur : 1 415 mm ;
- empattement : 2 720 mm ;
- voie avant avec pneus 195/65R15 : 1 593 mm ;
- voie arrière avec pneus 195/65R15 : 1 604 mm.

Le tableau « Tires and Wheels » (page imprimée 10-6) inclut la dimension 195/65 R15.

La page Hyundai USA de comparaison de gamme affiche cependant une longueur de 184,1 pouces (environ 4 676 mm), une largeur de 71,9 pouces (environ 1 826 mm), une hauteur de 55,7 pouces (environ 1 415 mm), un empattement de 107,1 pouces (2 720 mm) et une garde au sol minimale de 5,5 pouces (environ 139,7 mm). Elle affiche pour les roues de 15 pouces des voies de 62,7 / 63,1 pouces.

**Conflit à résoudre :** la longueur 4 676 mm du site Hyundai USA ne correspond pas aux 4 710 mm du manuel propriétaire. La largeur diffère également de 1 mm après conversion/arrondi. Les valeurs de voie arrière diffèrent légèrement selon l'arrondi impérial ou la valeur métrique du manuel. Ne pas verrouiller la longueur globale avant de confirmer le marché et la finition exacts.

Sources :
- Manuel propriétaire 2025 : https://cdn.dealereprocess.org/cdn/servicemanuals/hyundai/2025-elantra.pdf
- Hyundai USA, comparaison des finitions : https://www.hyundaiusa.com/us/en/vehicles/2025-elantra/compare-specs

## Base de charge véhicule et pesée quatre roues

La masse à vide publiée (1 236–1 301 kg pour la gamme présentée) ne vaut ni GVWR, ni GAWR, ni charges réelles par roue. La variante SE exacte reste à confirmer. Le protocole d'identification, de relevé GVWR/GAWR et de pesée simultanée des quatre roues est défini dans `docs/mechanical/vehicle-load-basis-and-measurement-protocol-v1.md`; le registre machine est `cad/reports/vehicle/vehicle_load_basis_acquisition_v1.json`. Les hypothèses historiques de 1 600 kg, 60/40, facteur 1,5 et partage bras 60/40 restent non vérifiées.

## Utilisation provisoire dans les schémas

- Empattement : 2 720 mm, cohérent dans les deux sources.
- Voie avant : 1 593 mm pour la monte 15 pouces.
- Voie arrière : 1 604 mm selon le tableau métrique du manuel ; à vérifier avec une donnée non arrondie.
- Longueur hors tout : afficher les deux valeurs, 4 676 mm et 4 710 mm, jusqu'à résolution.
- Garde au sol : environ 140 mm minimale, sans la traiter comme un couloir continu.

## Clarification retenue pour le véhicule de travail SE (États-Unis)

Après vérification de la page officielle Hyundai USA dédiée à la finition SE 2025, les dimensions de travail retenues provisoirement sont :
- longueur : 184,1 in ≈ **4 676 mm** ;
- largeur : 71,9 in ≈ **1 826 mm** ;
- hauteur : 55,7 in ≈ **1 415 mm** ;
- empattement : 107,1 in ≈ **2 720 mm** ;
- garde au sol minimale : 5,5 in ≈ **140 mm** ;
- voie 15 pouces : 62,7 / 63,1 in ≈ **1 593 / 1 603 mm**.

Le manuel propriétaire général indique 4 710 mm de longueur et 1 825 mm de largeur. Comme ce manuel couvre plusieurs modèles/équipements, la page spécifique SE est privilégiée pour le véhicule de travail. Les valeurs générales du manuel restent tracées et ne sont pas supprimées. Pour la voie arrière, le manuel donne 1 604 mm contre environ 1 603 mm après conversion de 63,1 pouces.

**Paramètre CAO provisoire : longueur SE = 4 676 mm.** À reconfirmer sur la fiche VIN / véhicule exact avant une CAO de précision.
Source trim-specific : https://www.hyundaiusa.com/us/en/vehicles/2025-elantra/se
