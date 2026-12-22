# TR24×5 — estimations interpolées du seuil d'excentricité NU202 V1

**Statut :** post-traitement de présélection — estimations par interpolation, pas limites de fonctionnement validées.  
**Référence :** étude des roulements flottants V2, fondée sur les réactions signées et les partages dérivés d'excentricité/frottement.  
**Roulement :** SKF NU202 ECP — seuil minimal du modèle à 1 504,893 tr/min.

## 1. Objectif

La V2 montre que la réaction radiale minimale aux deux appuis extérieurs dépend fortement de l'excentricité de la charge et du partage de couple entre les vis. Cette note interpole le ratio de charge minimale NU202 entre les cas discrets disponibles pour estimer où il atteint 1 :

`ratio = réaction radiale extérieure minimale / charge minimale NU202`

Le ratio égal à 1 correspond uniquement à la frontière du critère SKF de charge minimale employé dans l'écran V2. Il ne signifie pas que le roulement est sélectionné ou que l'assemblage est sûr.

## 2. Résultats interpolés — frottement nominal μ = 0,12 / 0,12

| Charge utile | Côté chargé | Points discrets du ratio NU202 | Excentricité interpolée pour ratio = 1 |
|---:|---|---|---:|
| 420 kg | Droite | 0 mm: 1,2376 ; 28 mm: 1,0386 ; 56 mm: 0,7905 | **32,36 mm** |
| 420 kg | Gauche | 0 mm: 1,2376 ; 28 mm: 0,9975 ; 56 mm: 0,7580 | **27,71 mm** |
| 720 kg | Droite | 0 mm: 1,800 ; 28 mm: 1,504 ; 56 mm: 1,137 ; 84 mm: 0,770 | **66,44 mm** |
| 720 kg | Gauche | 0 mm: 1,800 ; 28 mm: 1,444 ; 56 mm: 1,089 | Non encadré jusqu'à 56 mm |

Les valeurs sont calculées par interpolation linéaire entre les deux points adjacents qui encadrent le ratio 1. La direction de l'excentricité n'est pas interchangeable : les résultats gauche/droite diffèrent en raison des signes d'efforts et des réactions de palier dans le balayage signé.

## 3. Sensibilité au frottement des filetages

Pour la charge 420 kg avec la charge utile décalée à droite de 28 mm, les cas V2 donnent :

| Cas | μ gauche / droite | Part de couple gauche / droite | Réaction extérieure minimale | Ratio NU202 |
|---|---:|---:|---:|---:|
| Frottement élevé du côté chargé | 0,09 / 0,15 | 33,0 / 67,0 % | 49,90 N | 0,848 |
| Frottement faible du côté chargé | 0,15 / 0,09 | 48,2 / 51,8 % | 72,98 N | 1,241 |

Le critère passe/échoue s'inverse pour le même décalage nominal de 28 mm lorsque les coefficients de frottement sont inversés entre les deux vis. Les seuils d'excentricité du tableau précédent ne doivent donc pas être généralisés à des frottements différents de 0,12/0,12.

Les cas centrés à μ = 0,09/0,15 et 0,08/0,16 donnent respectivement des ratios NU202 d'environ 1,083 et 1,016 : le deuxième ne conserve qu'une marge très faible.

## 4. Interprétation et limites

- Les valeurs de 32,36 mm, 27,71 mm et 66,44 mm sont des interpolations entre scénarios discrets. Le modèle de poutre/engrenage n'a pas été relancé à ces excentricités intermédiaires.
- Le cas 720 kg chargé à gauche passe encore le critère à 56 mm, mais aucun point à 84 mm côté gauche n'est disponible. Il serait incorrect d'annoncer un seuil précis ou d'extrapoler cette branche.
- Le partage des charges est obtenu avec un corps rigide à deux appuis, une géométrie de charge et des coefficients de frottement supposés. Il n'est pas mesuré.
- La géométrie d'engrenage conique dans la CAO reste une enveloppe de cônes sans dents ni contact réel ; les efforts sont un balayage signé de présélection.
- Le seuil minimal de fonctionnement n'est ni un calcul de durée de vie ISO 281, ni un contrôle de sécurité statique ISO 76, ni une validation de montage, d'alignement, de lubrification ou de température.
- Aucun roulement ni arbre n'a été fabriqué ou testé ; aucun véhicule n'a été levé.

## 5. Conclusion d'ingénierie

Pour le scénario nominal μ = 0,12/0,12, le NU202 atteint le seuil du critère minimal vers 28 à 32 mm d'excentricité à 420 kg selon le côté chargé ; vers 66 mm à 720 kg côté droit. Ces résultats indiquent une forte sensibilité du palier libre à l'excentricité et au frottement, mais ils ne constituent pas des limites d'utilisation admissibles.

Avant sélection, il faut mesurer les réactions des appuis et les couples des vis, fixer l'enveloppe réelle d'excentricité, puis refaire les vérifications complètes de durée de vie, de sécurité statique, de fatigue d'arbre, d'ajustements, de dilatation et de lubrification.

## 6. Fichiers reproductibles

- Script : `simulation/experiments/mechanical-design/screen_tr24x5_nu202_eccentricity_threshold_v1.py`
- Tests : `tests/test_tr24x5_nu202_eccentricity_threshold_v1.py`
- JSON : `simulation/results/tr24x5_nu202_eccentricity_threshold_v1/tr24x5_nu202_eccentricity_threshold_v1.json`
- Seuils interpolés : `nu202_eccentricity_threshold_estimates_v1.csv`
- Sensibilité de frottement : `nu202_thread_friction_sensitivity_v1.csv`
- Source : `simulation/results/tr24x5_loadshare_floating_bearing_candidates_v2/tr24x5_loadshare_floating_bearing_candidates_v2.json`

**Note de sauvegarde :** les fichiers de cette étude ont été créés dans la copie de récupération située sur le SSD interne. Ils ne sont pas encore réintégrés au dépôt externe endommagé ni committés.
