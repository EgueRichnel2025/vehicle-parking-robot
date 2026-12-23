<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# TR24×5 — écran documentaire de candidats servo 48 V v1

**Statut :** comparaison préliminaire de composants réels ; aucun moteur, variateur ou rapport n'est sélectionné. Les données du SM0803 ont été corrigées à partir du dessin exact Rev A1 et du manuel MBDV Rev B le 23 décembre 2026 ; une différence entre les manuels Rev A et Rev B demeure à faire confirmer pour le frein.

## 1. Candidats documentés

Les fiches officielles Applied Motion / MOONS' décrivent deux servomoteurs 48 V de la gamme SM, compatibles avec les variateurs MBDV :

| Référence | Puissance | Couple continu | Couple de pointe | Vitesse nominale | Courant nominal |
|---|---:|---:|---:|---:|---:|
| SM0602GSL-KCY-BNV | 400 W | 1,27 N·m | 3,8 N·m | 3 000 tr/min | 11,8 A RMS |
| SM0803GSL-KCY-BNV | 750 W | 2,4 N·m | 7,2 N·m | 3 000 tr/min | 19,2 A RMS |

Les deux disposent d'un enroulement 48 V et d'un codeur incrémental magnétique 16 bits. Les variantes BNV comportent un frein électromagnétique 24 V. Les modèles et variantes doivent être confirmés par devis et documentation de commande avant toute intégration.

## 2. Correspondance préliminaire avec notre enveloppe historique

Le cas 720 kg par roue provient d'un ancien scénario de modèle mono-coin, fondé sur une masse véhicule, une répartition avant et un facteur dynamique non vérifiés. Le couple de sortie total des deux vis utilisé ici est 5,6167 N·m ; le facteur de service historique 2 est déjà inclus. Ce n'est pas une charge nominale ou une exigence d'essai validée.

L'écran conserve le rendement combiné de 85 % comme hypothèse, et les vitesses vis de pointe de 640,38 tr/min provenant de la trajectoire smoothstep de 8 s. Pour chaque rapport global i :

    n_moteur = 640,38 × i
    T_moteur = 5,6167 / (i × 0,85)

| Rapport global | Vitesse moteur au pic | Couple moteur demandé | Lecture vis-à-vis du SM0803 (2,4 N·m continus, 3 000 tr/min nominaux) |
|---:|---:|---:|---|
| 2:1 | 1 281 tr/min | 3,304 N·m | Au-dessus du couple continu ; zone de pointe, durée non qualifiée |
| 2,342:1 | 1 500 tr/min | 2,823 N·m | Au-dessus du couple continu |
| 3:1 | 1 921 tr/min | 2,203 N·m | Sous le couple continu, mais marge faible (~8,2 %) |
| 4:1 | 2 562 tr/min | 1,652 N·m | Sous le couple continu, marge nominale ~31,2 % |

Le scénario 4:1 paraît donc plus intéressant sur la seule comparaison couple continu/vitesse, pour le cas 720 kg sans amortissement artificiel. Ce rapport n'est qu'un point à vérifier dans les architectures de réduction et de distribution : aucun réducteur catalogue, engrenage, poulie ou nombre de dents n'est encore choisi.

## 3. Comparaison des moteurs

### SM0602 — 400 W

Son couple nominal continu de 1,27 N·m est inférieur au couple moteur calculé dans le cas 720 kg pour tous les rapports testés de 2:1 à 4:1. Il entrerait donc dans la zone de pointe pour ce cas, même si les valeurs de pointe annoncées sont plus élevées. Sans durée de surcharge et répétabilité thermique, il n'est pas un bon point de départ pour la sensibilité 720 kg.

### SM0803 — 750 W

Le couple continu annoncé de 2,4 N·m permet un écran favorable du cas 720 kg à 4:1. Le dessin exact Rev A1 indique une vitesse mécanique maximale de 3 900 tr/min, un courant nominal de 19,2 A RMS, un couple de calage continu de 3,0 N·m et un courant de calage continu de 21,7 A RMS. Le couple de pointe est de 7,2 N·m et le courant de pointe de 56,7 A RMS ; la durée admissible et la répétition des pics restent à confirmer.

La version freinée pèse 3,4 kg, a une longueur de corps d'environ 156,8 mm selon le dessin, une inertie rotorique de 0,97×10⁻⁴ kg·m² et des limites de charge d'arbre de 90 N axial et 270 N radial (conditions de vie L10 indiquées au dessin : 20 000 h à 2 000 tr/min). Le dessin indique également une résistance thermique montée de 1,04 °C/W, une constante thermique de 22 min et un dissipateur de référence de 240×240×6 mm. Les conditions de refroidissement doivent être reproduites ou justifiées. Les efforts de poulie, de courroie ou d'engrenage sur cet arbre devront respecter ces limites ou être repris par un support externe approprié.

## 4. Variateur compatible

Le fabricant annonce deux variantes de variateur :

| Référence | Axes | Bus principal | Courant continu / pointe par axe |
|---|---:|---:|---:|
| MBDV-520AC-H01 | 1 | 24–60 V DC | 20 / 60 A RMS |
| MBDV-2X-520AC | 2 | 24–60 V DC | 20 / 60 A RMS |

Pour l'architecture étudiée — un moteur avec une transmission mécanique commune vers les deux vis — le modèle mono-axe est le plus proche du schéma proposé. Le variateur double axe commanderait deux moteurs indépendants ; ce n'est pas un synchroniseur mécanique et il demanderait une stratégie de synchronisation, de défaut et de sécurité séparément validée.

Le moteur 750 W annonce 18,8 A RMS nominaux et 56,7 A RMS de pointe, proches des limites 20 A et 60 A du variateur. Cela laisse peu de marge de courant nominal au niveau du matériel associé et impose de vérifier les déclassements, conditions thermiques, tolérances, limites de courant et conditions du bus avec le fabricant.

Le MBDV demande une alimentation principale 24–60 V DC et une alimentation de boucle de commande 24 V DC selon le manuel. Le courant nominal exact du SM0803 est 19,2 A RMS, soit 96 % du courant continu nominal de 20 A du MBDV ; son courant de calage continu annoncé (21,7 A RMS) dépasse les 20 A du variateur, alors que son courant de pointe (56,7 A RMS) représente 94,5 % des 60 A de pointe. Le variateur peut donc limiter la zone de couple élevé : le couple disponible et le comportement thermique doivent être confirmés sur la courbe exacte et les limites du variateur. La batterie réelle et sa plage de tension en charge ne sont pas confirmées. Le variateur ne dispose pas de résistance de régénération intégrée ; le manuel prévoit un élément externe et donne 10 Ω comme résistance minimale. Sa puissance et son énergie doivent être calculées sur le vrai cycle de freinage.

## 5. Frein : limite importante

Le dessin exact SM0803GSL-KCY-BNV Rev A1 indique 4,0 N·m de couple statique de friction et une alimentation 24 V DC. Le manuel MBDV Rev B indique également 4,0 N·m pour le bâti 80 mm, 0,42 A et 10 W en état libéré, avec un temps de libération inférieur à 25 ms et un temps d'application inférieur à 70 ms. Attention à la révision : le manuel MBDV Rev A indiquait 3,2 N·m, 0,4 A et 9,6 W pour le groupe SM0803 750 W. La valeur exacte doit donc être confirmée par écrit par Applied Motion pour la référence et la révision livrées.

Le constructeur indique explicitement que ce frein sert à maintenir la position lorsque le moteur est désactivé et ne doit pas être utilisé pour décélérer le mouvement normal. Il ne remplace donc ni un frein de service dimensionné pour les arrêts dynamiques, ni un verrouillage mécanique indépendant qualifié, ni l'analyse de sécurité en perte d'alimentation. Le verrou mécanique existant demeure lui aussi à vérifier.

## 6. Autres scénarios non fusionnés

- Le cas analytique adverse de 6,8458 N·m sur la paire est conservé séparément des cas MuJoCo. À 4:1 et 85 % supposé, il correspond à environ 2,014 N·m côté moteur, mais son modèle de frottement et son facteur d'actionneur sont différents.
- Le cas MuJoCo 720 kg avec amortissement MJCF de 0,02 N·m·s/rad demande environ 10,9816 N·m sur la paire. Cette valeur est une sensibilité non calibrée, pas une perte physique. À 4:1 elle demande environ 3,230 N·m côté moteur, supérieure au couple continu ; le contrôle de pointe, de courbe et de durée reste indispensable.

Les maxima ou couples issus de scénarios différents ne doivent pas être additionnés.

## 7. Décision et inconnues bloquantes

Le SM0803 750 W associé au MBDV mono-axe constitue une piste documentaire à approfondir, pas une sélection. Le rapport 4:1 apparaît comme une valeur de travail intéressante dans le seul écran couple continu du scénario 720 kg. Avant sélection, il faut encore :

1. confirmer la tension batterie minimale, nominale et maximale ;
2. obtenir une courbe couple-vitesse officielle pour la référence et le frein exacts, plus durée/fréquence de surcharge ;
3. vérifier le cycle thermique, refroidissement et déclassement du variateur ;
4. choisir et dimensionner le réducteur et la distribution commune, avec rendement mesuré ou fournisseur ;
5. vérifier les charges radiales/axiales sur arbre moteur et roulements externes ;
6. caractériser les pertes réelles et l'asymétrie des deux vis ;
7. définir le frein de service, le verrou indépendant, l'arrêt d'urgence et la régénération ;
8. obtenir un devis, le délai et la confirmation de livraison au Bénin ;
9. faire réaliser une revue d'ingénierie indépendante avant tout essai.

## 8. Sources officielles consultées

- Applied Motion, MBDV Hardware Manual, document 920-0164 Rev. B, 3 septembre 2025 : https://applied-motion.s3.amazonaws.com/documents/Manuals/MBDV%20Hardware%20Manual_RevB_920-0164_.pdf
- Applied Motion, MBDV Hardware Manual, document 920-0164 Rev. A, 1 septembre 2023 (référence antérieure à la différence de valeur de frein) : https://applied-motion.s3.amazonaws.com/documents/Manuals/920-0164_RevA_MBDV%20Hardware%20Manual_interactive.pdf
- Applied Motion, SM0803GSL-KCY-BNV drawing/specifications: https://applied-motion.s3.amazonaws.com/documents/2D-Drawing/SM0803GSL-KCY-BNV_RevA1.pdf
- Applied Motion, SM Series product release: https://www.applied-motion.com/s/article/Product-Release-Announcement-SM-Series-Servo-Motors
- Applied Motion, MBDV product release: https://www.applied-motion.com/s/article/Product-Release-Announcement-MBDV-Servo-Drives-and-Cables
- Applied Motion, SM0803 brake motor product page: https://www.applied-motion.com/s/product/servo-motorsm0803gslkcybnv/01t5i000000y18AAAQ

## 9. Fichiers reproductibles

- Entrée : simulation/inputs/mechanical-design/tr24x5_servo_motor_candidate_screen_v1.json
- Écran : simulation/experiments/mechanical-design/screen_tr24x5_servo_motor_candidates_v1.py
- Résultat JSON : simulation/results/tr24x5_servo_motor_candidate_screen_v1/tr24x5_servo_motor_candidate_screen_v1.json
- Résultat CSV : simulation/results/tr24x5_servo_motor_candidate_screen_v1/tr24x5_servo_motor_candidate_ratio_screen_v1.csv
- Tests : tests/test_tr24x5_servo_motor_candidate_screen_v1.py

**Conclusion : aucun composant n'est sélectionné.** Aucun essai physique, dimensionnement final, FEA, fabrication ou chargement n'est autorisé par cet écran.

La durée de pointe admissible et la fréquence de répétition des surcharges doivent être confirmées par écrit par le fabricant ; elles ne sont pas déduites de la seule valeur de couple maximal.
