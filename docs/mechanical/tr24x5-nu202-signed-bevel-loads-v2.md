<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# TR24×5 — Efforts coniques signés et sensibilité de partage V2

**Statut : recalcul des forces de denture à diamètre moyen, balayage paramétrique des signes et du partage de couple, et criblage poutre/entaille de l'arbre monobloc. Ce document ne constitue ni un calcul ISO 10300/AGMA complet, ni une validation de roulement, ni une libération de fabrication.**

## 1. Correction nécessaire des écrans V1

L'audit des données d'entrée a révélé deux écarts entre l'écran de forces précédent et l'assemblage CAO V3 :

1. L'ancienne fonction de calcul utilisait le diamètre primitif extérieur pour calculer la force tangentielle. Pour un engrenage conique droit, les références techniques consultées utilisent le diamètre primitif moyen au milieu de la largeur de face.
2. La géométrie de l'écran renseignait 8 mm de largeur de face pour les couples latéraux 20/47, mais les forces de denture des cas de charge étaient produites avec la largeur par défaut de 6 mm. La V3 utilise 8 mm sur les réductions latérales et 10 mm sur le couple central 20/20.

Les anciens efforts, réactions et contraintes dérivés de ces entrées ne doivent donc plus être utilisés seuls pour dimensionner l'arbre. Ils sont conservés pour la traçabilité ; les résultats V2 les remplacent dans la suite de l'étude.

## 2. Méthode corrigée

Le diamètre moyen au milieu de la face est calculé par :

    dm = d − b × sin(δ)
    Ft = 2T / dm

où d est le diamètre primitif, b la largeur réelle de face, δ l'angle du cône primitif et T le couple transmis au membre de référence.

Les efforts radiaux et axiaux sont ensuite déduits de la pression de référence de 20° et des angles de cône primitifs. La sélection du membre porté par l'arbre est explicite : les deux pignons latéraux, mais la roue centrale.

Les largeurs de face sont contrôlées automatiquement contre les métadonnées de l'assemblage V3 avant la génération du balayage.

## 3. Géométrie et forces corrigées

| Maillage | Dents | Module | Face | Diamètres primitifs moyens |
|---|---:|---:|---:|---:|
| Réduction latérale | 20/47 | 1,5 mm | 8 mm | pignon 26,868 mm ; roue 63,139 mm |
| Renvoi central | 20/20 | 2,5 mm | 10 mm | 42,929 mm sur chaque membre |

Les efforts calculés en partage nominal 50/50 sont :

| Cas | Latéral Ft | Latéral Fr pignon | Latéral Fa pignon | Central Ft | Central Fr roue = Fa roue |
|---|---:|---:|---:|---:|---:|
| MuJoCo 420 kg, SF=2 | 61,15 N | 20,48 N | 8,72 N | 83,02 N | 21,37 N |
| MuJoCo 720 kg, SF=2 | 88,96 N | 29,79 N | 12,68 N | 120,78 N | 31,08 N |
| Analytique défavorable | 108,43 N | 36,31 N | 15,45 N | 147,21 N | 37,89 N |
| Damping 0,02 non calibré | 173,93 N | 58,25 N | 24,79 N | 236,14 N | 60,77 N |

À 420 kg, par exemple, Ft du pignon latéral passe de 54,77 N dans l'ancien écran à 61,15 N avec le diamètre moyen et la largeur V3 réelle. Ft du renvoi central passe de 71,28 N à 83,02 N.

## 4. Signes des efforts et hypothèses

Le modèle suppose des engrenages coniques droits à angle de spirale nul. Les pièces CAO actuelles sont des enveloppes coniques sans denture : elles ne définissent ni la main de denture, ni le contact réel, ni la phase d'assemblage.

Pour les engrenages coniques droits, le manuel Timken indique que les directions de poussée et de séparation ne changent pas lors de l'inversion de rotation, tandis que la force tangentielle change de sens. Le calcul V2 applique donc l'inversion du signe tangentiel, sans retourner automatiquement les autres composantes.

Les conventions de travail sont :

- les engrènements latéraux résistent au couple transmis par l'arbre ; leurs forces tangentielles sont représentées avec un signe global commun ;
- le maillage central fournit le couple à l'arbre ; sa force tangentielle est de signe opposé à celles des deux sorties ;
- les deux pignons latéraux suivent les axes sortants inscrits dans la V3 : −X à gauche et +X à droite ;
- les forces radiales dans le plan Y sont balayées dans les deux sens, avec une direction commune pour la paire latérale ; la direction radiale centrale est balayée indépendamment ;
- le signe de la poussée axiale de la roue centrale est balayé dans les deux sens, car le côté de contact réel n'est pas défini par la CAO sans denture.

Le balayage couvre 96 configurations par étude : trois répartitions de couple (50/50, 60/40, 70/30), quatre combinaisons de signes radiaux et deux sens de rotation. Les partages 60/40 et 70/30 sont des sensibilités à couple total constant, pas des mesures de charge réellement partagée.

## 5. Effet sur la charge minimale des NU202

Le minimum de charge NU202 estimé par la formule catalogue reprise dans le projet est de **58,82 N** à 1 504,893 tr/min. Le tableau indique la plus faible réaction radiale d'un des deux NU202 extérieurs, parmi les orientations testées.

| Cas | Partage gauche/droite | Réaction minimale NU202 | Ratio / 58,82 N | Résultat sur le balayage |
|---|---:|---:|---:|---|
| 420 kg | 50/50 | 72,79 N | 1,238 | Passe |
| 420 kg | 60/40 | 58,09 N | 0,988 | Échec sur certaines orientations |
| 420 kg | 70/30 | 43,40 N | 0,738 | Échec |
| 720 kg | 50/50 | 105,84 N | 1,800 | Passe |
| 720 kg | 60/40 | 84,45 N | 1,436 | Passe |
| 720 kg | 70/30 | 63,06 N | 1,072 | Passe avec faible marge |
| Analytique | 50/50 | 128,99 N | 2,193 | Passe |
| Analytique | 60/40 | 102,91 N | 1,750 | Passe |
| Analytique | 70/30 | 76,84 N | 1,306 | Passe |

Le NU202 ne passe donc plus de façon robuste le cas 420 kg : un partage 60/40 suffit à faire tomber la réaction la plus faible sous 58,82 N dans au moins une configuration. En 720 kg, le partage 70/30 ne laisse qu'environ 7,2 % de marge.

Le cas avec damping 0,02 présente des ratios supérieurs, mais ce paramètre reste non calibré et ne constitue pas le scénario nominal.

## 6. Poussée axiale sur la paire centrale 7204

Les poussées latérales sont opposées selon les axes sortants gauche et droit. Elles s'annulent dans le modèle à 50/50, mais un partage inégal laisse une poussée résiduelle. Le signe de la poussée centrale reste encadré.

| Cas | Partage | Charge axiale paire minimale | Charge axiale paire maximale |
|---|---:|---:|---:|
| 420 kg | 50/50 | 21,37 N | 21,37 N |
| 420 kg | 60/40 | 17,88 N | 24,85 N |
| 420 kg | 70/30 | 14,40 N | 28,34 N |
| 720 kg | 50/50 | 31,08 N | 31,08 N |
| 720 kg | 60/40 | 26,01 N | 36,15 N |
| 720 kg | 70/30 | 20,94 N | 41,23 N |
| Analytique | 50/50 | 37,89 N | 37,89 N |
| Analytique | 70/30 | 25,52 N | 50,25 N |

Ces valeurs sont la résultante axiale externe de l'arbre, pas les charges internes par rangée du montage 7204 DB/O. La précharge, le partage interne entre roulements et les moments de renversement restent à calculer.

## 7. Contraintes de raccordement de l'arbre monobloc

Le calcul combine trois plans de poutre : radial Y, tangentiel Z et poids propre. Les réactions sont vectoriellement combinées aux supports et les moments aux douze racines d'épaulement du modèle monobloc. Les facteurs Kt de flexion sont théoriques ; la torsion est balayée avec Kts jusqu'à 3. La borne Kts=3 est une sensibilité, pas une valeur certifiée.

| Cas | Partage | Von Mises max à Kts=3 | Racine critique |
|---|---:|---:|---|
| 420 kg | 50/50 | 13,06 MPa | Ø22/Ø15 droit, X=−25,5 mm |
| 420 kg | 60/40 | 15,52 MPa | Ø15/Ø22 gauche, X=−414,5 mm |
| 420 kg | 70/30 | 18,11 MPa | Ø15/Ø22 gauche, X=−414,5 mm |
| 720 kg | 50/50 | 19,00 MPa | Ø22/Ø15 droit, X=−25,5 mm |
| 720 kg | 60/40 | 22,58 MPa | Ø15/Ø22 gauche, X=−414,5 mm |
| 720 kg | 70/30 | 26,34 MPa | Ø15/Ø22 gauche, X=−414,5 mm |
| Analytique | 50/50 | 23,15 MPa | Ø22/Ø15 droit, X=−25,5 mm |
| Analytique | 60/40 | 27,52 MPa | Ø15/Ø22 gauche, X=−414,5 mm |
| Analytique | 70/30 | 32,11 MPa | Ø15/Ø22 gauche, X=−414,5 mm |
| Damping non calibré | 70/30 | 51,50 MPa | Ø15/Ø22 gauche, X=−414,5 mm |

Le partage inégal déplace le raccordement dimensionnant vers le côté qui reçoit la part de couple la plus élevée. Cette tendance doit être conservée dans l'analyse locale 3D à venir.

## 8. Réactions de la paire centrale : deux grandeurs à distinguer

Pour 720 kg en partage 50/50, la résultante radiale externe maximale de la paire centrale 7204 atteint environ **152,93 N**, tandis que la réaction radiale locale maximale à une station 7204 atteint **267,14 N**. Pour le cas analytique 50/50, ces valeurs sont environ **186,37 N** et **325,58 N**. Elles ne sont pas interchangeables dans le dimensionnement du montage DB/O.

## 9. Limites

- Les engrenages V3 restent des cônes visuels sans dents, sans ligne de contact, sans jeu ni main de denture ; le côté de contact réel reste inconnu.
- Les signes radiaux et le signe axial central sont traités en enveloppe paramétrique, pas résolus par une denture finale.
- Le calcul au diamètre moyen reste une estimation de force au milieu de la face ; il ne remplace pas une notation ISO 10300/AGMA, une analyse de contact ou la vérification de flexion du pied de dent.
- Les répartitions 60/40 et 70/30 sont des sensibilités, pas des mesures de partage de charge entre cassettes.
- Les supports sont idéalisés ; la raideur, les jeux, la précharge, l'alignement et la flexibilité des carters ne sont pas modélisés.
- Les contraintes d'épaulement proviennent d'une poutre 1D et de facteurs théoriques ; aucune FEA 3D locale, fatigue complète ou sélection matière certifiée n'est effectuée.
- Aucun calcul ISO 281, aucune validation complète de sécurité statique ou de lubrification et aucune validation fournisseur ne sont réalisés.
- Aucun arbre n'a été fabriqué, aucun essai physique n'a été effectué et aucun véhicule n'a été soulevé.

## 10. Fichiers reproductibles

- Écran d'efforts coniques corrigé : `simulation/experiments/mechanical-design/screen_tr24x5_bevel_ratio_architectures_v2.py`
- Résultats d'architecture V2 : `simulation/results/tr24x5_bevel_ratio_architectures_v2/`
- Balayage signé V2 : `simulation/experiments/mechanical-design/screen_tr24x5_nu202_signed_bevel_loads_v2.py`
- Résultats du balayage : `simulation/results/tr24x5_nu202_signed_bevel_loads_v2/`
- Tests : `tests/test_tr24x5_bevel_ratio_architectures_v2.py` et `tests/test_tr24x5_nu202_signed_bevel_loads_v2.py`
- Modèle d'arbre réutilisé : `simulation/experiments/mechanical-design/screen_tr24x5_nu202_monobloc_shaft_v1.py`

## 11. Références techniques

- Timken Engineering Manual, « Straight Bevel and Zerol Gearing with Zero Degrees Spiral », pages imprimées 34–35 : https://engineering.timken.com/wp-content/uploads/2024/08/Timken-Engineering-Manual.pdf
- KHK Gear Technical Reference, section 12.2, « Forces in an Intersecting Axes Gear Mesh », page 700 : https://d2t1xqejof9utc.cloudfront.net/files/227482/gear_guide1.pdf

## Suite — comparaison actualisée des candidats de roulement

Les réactions de ce balayage ont été utilisées pour recalculer les critères de charge minimale du NU202, N204, NU204 et 6204, avec une sensibilité de viscosité pour le 6204. La comparaison est documentée dans `docs/mechanical/tr24x5-signed-floating-bearing-candidates-v1.md`. Elle confirme que le NU202 échoue à 420 kg dès un partage 60/40 et que le 6204 ne passe qu'en fonction de la viscosité réelle et du partage, sous réserve de résoudre son interface coulissante.
