# TR24×5 — comparaison des roulements flottants avec partage de charge physique V2

**Statut :** présélection par charge minimale uniquement — aucun roulement sélectionné.  
**Vitesse de calcul :** 1 504,893 tr/min.  
**Source mécanique :** `simulation/results/tr24x5_nu202_loadshare_bevel_loads_v3/tr24x5_nu202_loadshare_bevel_loads_v3.json`.

## 1. Objet de la reprise

La première comparaison des roulements utilisait trois partages de couple paramétriques (50/50, 60/40 et 70/30). Ces répartitions ne représentaient pas une mesure du comportement des deux vis.

La V2 reprend le partage issu du modèle statique à deux appuis : excentricité de la charge utile et coefficients de frottement indépendants des deux filetages TR24×5. Ces couples sont ensuite propagés dans le calcul signé des engrenages coniques et des réactions d'arbre V3.

Le résultat source contient 384 scénarios signés (12 scénarios de partage × 4 cas de charge × 4 combinaisons de signes radiaux × 2 sens de rotation), regroupés ici en 48 lignes (12 × 4). Chaque groupe conserve la réaction radiale minimale des deux appuis extérieurs sur les orientations et sens examinés.

## 2. Méthode de vérification

Pour chaque groupe, le comparateur retient :

`P_r,min = min(R_{gauche,min}, R_{droite,min})`

Cette réaction minimale est comparée à la charge minimale de fonctionnement calculée pour chaque référence. Les contrôles des roulements à rouleaux utilisent :

`P_min = k_r (6 + 4 n/n_ref) (d_m/100)^2 × 1000`

avec `d_m=(d+D)/2`, les dimensions en mm et le résultat en N.

Pour le SKF 6204, le modèle paramétrique utilisé est :

`P_min = k_r (ν n/1000)^(2/3) (d_m/100)^2 × 1000`

où `ν` est la viscosité cinématique de l'huile de base en cSt à la température réelle de fonctionnement. Le code calcule aussi la viscosité maximale correspondant à la réaction radiale disponible. Une classe ISO VG annoncée à 40 °C ne remplace pas cette viscosité réelle.

Le ratio de marge publié est :

`ratio = P_r,min / P_min`

Un ratio supérieur ou égal à 1 satisfait uniquement ce filtre de charge minimale. Il ne constitue ni une durée de vie calculée ni une sélection complète.

## 3. Références comparées

| Référence | Dimensions d × D × B (mm) | C (N) | C0 (N) | Pu (N) | Seuil minimal calculé (N) |
|---|---:|---:|---:|---:|---:|
| SKF NU 202 ECP | 15 × 35 × 11 | 12 500 | 10 200 | 1 220 | 58,82 |
| SKF N 204 ECP | 20 × 47 × 14 | 28 500 | 22 000 | 2 750 | 85,57 |
| SKF NU 204 ECP | 20 × 47 × 14 | 28 500 | 22 000 | 2 750 | 106,96 |
| SKF 6204 | 20 × 47 × 14 | 13 500 | 6 550 | 280 | Dépend de ν |

Les données catalogue et coefficients `k_r` sont repris du comparateur V1 antérieur. Ils doivent être confirmés sur la fiche technique fabricant correspondant exactement à la variante et à la génération retenues avant tout dimensionnement final.

## 4. Résultats représentatifs — charge de 420 kg

Les résultats ci-dessous sont les minima sur toutes les orientations et les deux sens d'entraînement calculés pour chaque scénario.

| Scénario | Couple gauche/droite | Réaction extérieure minimale (N) | Ratio NU202 | Ratio N204 | Ratio NU204 | NU202 |
|---|---:|---:|---:|---:|---:|---|
| Charge centrée, μ = 0,12/0,12 | 50,0/50,0 % | 72,79 | 1,238 | 0,851 | 0,681 | Passe |
| Excentricité +28 mm | 40,4/59,6 % | 61,09 | 1,039 | 0,714 | 0,571 | Passe, marge faible |
| Excentricité −28 mm | 59,6/40,4 % | 58,67 | 0,997 | 0,686 | 0,548 | Échec marginal |
| Excentricité +56 mm | 30,8/69,2 % | 46,49 | 0,790 | 0,543 | 0,435 | Échec |
| Excentricité −56 mm | 69,2/30,8 % | 44,55 | 0,758 | 0,521 | 0,417 | Échec |
| Excentricité +84 mm | 20,7/79,3 % | 31,91 | 0,543 | 0,373 | 0,298 | Échec |
| μ gauche/droite = 0,09/0,15, charge centrée | 42,1/57,9 % | 63,72 | 1,083 | 0,745 | 0,596 | Passe |
| μ gauche/droite = 0,08/0,16, charge centrée | 39,5/60,5 % | 59,73 | 1,016 | 0,698 | 0,558 | Passe, marge très faible |
| Côté droit chargé, frottement droit élevé | 33,0/67,0 % | 49,90 | 0,848 | 0,583 | 0,466 | Échec |
| Côté droit chargé, frottement droit faible | 48,2/51,8 % | 72,98 | 1,241 | 0,853 | 0,682 | Passe |

**Lecture :** même le NU202 ne satisfait pas tous les cas 420 kg. Le cas +28 mm passe avec peu de marge, tandis que le cas opposé −28 mm tombe juste sous le seuil. À 56 et 84 mm, les réactions minimales sont nettement insuffisantes pour ce critère. Le changement de signe de l'excentricité modifie aussi la réaction la plus faible, car l'effort de chaque branche est redistribué vers les roulements correspondants.

## 5. Résultats représentatifs — charge de 720 kg

| Scénario | Couple gauche/droite | Réaction extérieure minimale (N) | Ratio NU202 | Ratio N204 | Ratio NU204 | NU202 |
|---|---:|---:|---:|---:|---:|---|
| Charge centrée, μ = 0,12/0,12 | 50,0/50,0 % | 105,84 | 1,800 | 1,237 | 0,990 | Passe |
| Excentricité +28 mm | 40,2/59,8 % | 88,47 | 1,504 | 1,034 | 0,827 | Passe |
| Excentricité −28 mm | 59,8/40,2 % | 84,95 | 1,444 | 0,993 | 0,794 | Passe |
| Excentricité +56 mm | 30,5/69,5 % | 66,87 | 1,137 | 0,781 | 0,625 | Passe |
| Excentricité −56 mm | 69,5/30,5 % | 64,06 | 1,089 | 0,749 | 0,599 | Passe |
| Excentricité +84 mm | 20,7/79,3 % | 45,28 | 0,770 | 0,529 | 0,423 | Échec |

Le NU202 passe les scénarios 720 kg centrés et les cas d'excentricité jusqu'à 56 mm de cette liste, mais échoue à 84 mm. Le N204 ne passe que certains cas plus chargés et mieux équilibrés. Le NU204, malgré la même enveloppe 20 × 47 × 14 mm, présente un seuil minimal plus élevé dans le modèle retenu et reste sous le seuil dans les cas représentés.

Les deux cas supplémentaires (`analytical_worst_arm` et `mujoco_720kg_damping002_sf2`) sont présents dans les CSV/JSON de sortie et dans les 48 groupes calculés ; le tableau ci-dessus se limite aux cas physiques de référence 420 et 720 kg.

## 6. Lecture du 6204 et de la lubrification

Le 6204 n'est pas validé par une simple comparaison à une huile ISO VG nominale. Pour les réactions observées, le calcul inverse donne une viscosité maximale admissible très variable : environ 87,8 cSt pour le cas 420 kg centré, environ 63,5–67,5 cSt pour les cas à 28 mm, et environ 25,5 cSt pour le cas 420 kg à 84 mm côté droit.

Pour le cas 720 kg centré, cette limite est d'environ 154 cSt ; elle descend à environ 43,1 cSt pour l'excentricité +84 mm. Ces valeurs sont des seuils issus du modèle de charge minimale, pas des recommandations de lubrifiant. La température du roulement, le grade et la formulation de l'huile, le mode de graissage et les pertes thermiques doivent être déterminés avant toute conclusion.

Le 6204 requiert en outre une bague extérieure coulissante ou une solution équivalente pour assurer le déplacement axial dans le palier libre. Le risque de glissement parasite, de fretting, d'usure, de perte de position et de protection axiale reste non traité. Son seuil minimal plus bas ne le rend donc pas automatiquement préférable.

## 7. Conséquences d'intégration

- **NU202 ECP :** cohérent avec le concept de tourillon Ø15 et logement Ø35 déjà étudié, mais l'épaulement, l'entretoise et les longueurs de guidage doivent être dessinés et vérifiés. Le passage à Ø15 réduit les sections locales de l'arbre ; les contraintes d'épaulement et la fatigue restent à dimensionner.
- **N204 ECP :** impose un arbre Ø20 et une géométrie d'épaulement/logement différente. Les exigences de butée du logement doivent être reprises de la fiche fabricant.
- **NU204 ECP :** conserve l'interface nominale Ø20 × Ø47, mais son seuil minimal calculé est le plus élevé des trois rouleaux cylindriques comparés ; une marge insuffisante demeure dans la majorité des cas représentatifs.
- **6204 :** le montage flottant externe demande une interface coulissante conçue, une stratégie anti-rotation de la bague, une protection axiale et des contrôles de rigidité et de fretting.

Aucune de ces interfaces n'a été modifiée dans la CAO à cette étape.

## 8. Limites et travaux obligatoires avant sélection

1. Mesurer ou borner expérimentalement l'excentricité réelle de la charge et les réactions sur les deux appuis.
2. Mesurer les couples des deux vis, les frottements filetés, le rendement des écrous et les pertes des paliers/engrenages.
3. Remplacer les enveloppes de cônes sans dents par une géométrie de denture, un contrôle de contact et une validation des efforts selon les méthodes/normes applicables.
4. Calculer la durée de vie selon ISO 281, la sécurité statique selon ISO 76, la fiabilité visée, la contamination, le graissage et la température.
5. Vérifier ajustements, épaulements, rigidité d'arbre, désalignement, jeux internes, dilatation et chemin des efforts axiaux.
6. Pour le 6204, concevoir et vérifier l'interface coulissante et la prévention du fretting avant de le considérer comme palier flottant.
7. Refaire les contrôles de résistance et fatigue de l'arbre avec les efforts confirmés, puis valider la fabrication et les essais de levage progressifs avec une charge instrumentée.

Les engrenages coniques CAO restent des surfaces de cônes primitives sans dents ni contact réel. Le calcul d'arbre reste une enveloppe poutre Euler–Bernoulli et une sensibilité d'entaille, pas une analyse EF 3D. Aucun palier ni arbre n'a été fabriqué ou testé ; aucun véhicule n'a été levé. Les résultats sont une présélection analytique et non une validation de sécurité.

## 9. Fichiers reproductibles

- Calcul : `simulation/experiments/mechanical-design/screen_tr24x5_loadshare_floating_bearing_candidates_v2.py`
- Tests : `tests/test_tr24x5_loadshare_floating_bearing_candidates_v2.py`
- JSON : `simulation/results/tr24x5_loadshare_floating_bearing_candidates_v2/tr24x5_loadshare_floating_bearing_candidates_v2.json`
- Synthèse des 48 groupes : `loadshare_bearing_load_case_summary_v2.csv`
- Comparaison des rouleaux cylindriques : `loadshare_cylindrical_roller_checks_v2.csv`
- Sensibilité de viscosité 6204 : `loadshare_6204_viscosity_checks_v2.csv`

Le statut machine reste `ECCENTRICITY_FRICTION_DERIVED_REACTION_MINIMUM_LOAD_SCREEN_NO_BEARING_SELECTED`.
