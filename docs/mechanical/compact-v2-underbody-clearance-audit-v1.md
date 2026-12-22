# Audit des dégagements sous caisse — robot compact v2 / Elantra SE 2025

- Date : 13 décembre 2026
- Statut : **dépistage géométrique AABB préliminaire, pas validation physique**

## Conclusion

Le robot compact v2 reste un candidat, mais le dégagement le plus préoccupant apparaît quand les bras sont déployés à l'avant : **31 mm** par rapport aux enveloppes supposées des bras inférieurs de suspension. L'arrière présente un minimum de **75 mm** par rapport au silencieux. Aucun chevauchement AABB 3D n'a été détecté dans les positions finales testées. Le mouvement de déploiement n'a pas encore fait l'objet d'une analyse de volume balayé.

## Résumé des contrôles

| État | Station | Obstacle le plus proche | Jeu AABB |
|---|---|---|---:|
| Entrée, robot replié | Avant | Tube d'échappement avant | 58 mm |
| Entrée, robot replié | Arrière | Échappement arrière / option catalyseur | 58 mm |
| Installé, robot replié | Avant | Enveloppe de protection moteur | 65 mm |
| Installé, robot replié | Arrière | Silencieux / traverse arrière | 75 mm |
| Position finale, bras déployés | Avant | Bras inférieurs de suspension extérieurs | **31 mm** |
| Position finale, bras déployés | Arrière | Silencieux arrière | 75 mm |

Les positions finales déployées présentent 15 recouvrements en plan à l'avant et 5 à l'arrière. Ces recouvrements XY sont des proximités à contrôler, pas des collisions 3D. Le contrôle AABB vertical compte zéro intersection 3D dans les deux stations.

## Ce que signifient vraiment ces chiffres

Les boîtes englobantes (AABB) simplifient chaque pièce en un volume rectangulaire. Les composants sous caisse proviennent d'une étude de topologie et de pièces : leurs noms/familles sont documentés, mais leurs coordonnées installées, sections et hauteurs sont largement supposées. Le rapport source indique qu'aucune géométrie de composant n'a été recalibrée sur des photos. En particulier, le garde inférieur moteur est une enveloppe illustrative ; les bras de suspension ont une topologie identifiée, mais leur position et section sont supposées ; les échappements ont des routages schématiques et une variante liée au VIN/aux émissions.

Le résultat de 31 mm devant les bras inférieurs est donc un **point de mesure prioritaire**, pas un dégagement garanti. Un stress test paramétrique montre que si la combinaison d'incertitude sur la position des composants, la hauteur du robot et le sol atteignait 20 mm, ce jeu tomberait à 11 mm ; à 30 mm, il ne resterait que 1 mm. Ces valeurs sont des scénarios de sensibilité, pas des tolérances mesurées.

## Réconciliation des anciens rapports

Le rapport `exhaust_robot_clearance_comparison_v1.json` utilise l'ancien robot v1 de 900 × 460 × 110 mm et donne des jeux de 37–38 mm. Ces chiffres ne doivent pas être utilisés pour le compact v2, dont l'enveloppe repliée est 620 × 384 × 90 mm. Pour compact v2, utiliser `robot_compact_v2_validation.json` et le présent audit.

La garde au sol Hyundai publiée est de 139,7 mm. Elle donne un jeu global théorique de 49,7 mm avec un robot de 90 mm et 24,7 mm avec l'enveloppe déployée de 115 mm. Cette comparaison globale n'indique pas où se trouve le point le plus bas du véhicule ; elle n'est donc pas une carte du corridor libre.

## Décision

Conserver compact v2 comme candidat de conception, sans figer les dimensions ni déclarer le passage validé. Le point prioritaire est la proximité des bras avant avec les bras inférieurs de suspension. La prochaine vérification doit porter sur un relevé réel du soubassement de la variante visée, puis sur le volume balayé complet des bras pendant leur déploiement et leur rétraction.

## Mesures à obtenir

1. À l'avant : hauteur et enveloppe 3D des bras inférieurs, berceau, traverse, protection moteur et échappement.
2. À l'arrière : hauteur et enveloppe du silencieux, du tuyau arrière et de la traverse de torsion.
3. Mesurer les points bas qui se trouvent dans le chemin d'entrée réel des deux robots.
4. Refaire le contrôle avec variantes d'échappement confirmées par VIN/étiquette émissions.
5. Simuler le volume balayé des bras, puis intégrer charge véhicule, déformation des pneus, tolérances de fabrication et irrégularités du sol.

## Livrables

- JSON : `cad/reports/robot/compact_v2_underbody_clearance_audit_v2.json`
- CSV : `cad/reports/robot/compact_v2_clearance_hotspots_v2.csv`
- Diagramme : `assets/diagrams/clearance/compact_v2_underbody_clearance_hotspots_v2.svg`
- Dépistage AABB bras déployés : `cad/reports/robot/compact_v2_deployed_underbody_aabb_audit_v1.json`

Aucun commit ni push n'a été effectué.
