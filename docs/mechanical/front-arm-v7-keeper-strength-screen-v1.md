# Dépistage de résistance V1 — retenue structurelle V7

**Date :** 14 décembre 2026
**Statut :** dépistage de premier ordre ; aucun dépassement trouvé dans les contrôles disposant d'un comparateur, mais deux contrôles de pression polymère n'ont volontairement aucun admissible. Pas une qualification de fabrication.

## 1. Charges et hypothèses

| Cas | Charge axiale I1 | Base |
|---|---:|---|
| Ancienne base V6/V2 | 1 228,8 N | μ=0,30, facteur 2 ; sensibilité d'actionnement antérieure, non recalibrée à la masse finale |
| Sensibilité haute actionnement | 2 175,5 N | μ=0,30, pente 5°, charge latérale hypothétique 500 N, course 2 s, facteur 2 |

La valeur haute n'est pas une valeur de poussée de blocage ou de coupure de l'actionneur certifiée. La limite d'effort réelle est inconnue. Le déplacement du bras sous charge véhicule est interdit.

## 2. Comparateurs

- Acier S355 proxy : Fy=355 MPa ; comparateur normal Fy/FOS2=177,5 MPa ; cisaillement Fy/√3/FOS2=102,48 MPa.
- Vis à épaulement ISO 7379 DS6,5 / M5 × 0,8, classe 12.9 proxy : Rp0,2,min=1 100 MPa pour le diamètre retenu ; comparateur de flexion Rp0,2/FOS2=550 MPa ; comparateur de cisaillement simplifié 0,58×Rp0,2/FOS2=319 MPa.
- ISO 898-1:2013 donne pour M5 classe 12.9 une charge d'épreuve de 13 800 N ; la table de section résistante M5 est 14,2 mm². La norme a été revue et confirmée en 2025. citeturn663096search0turn663096search1turn663096search3

Ces comparateurs ne constituent pas un calcul complet de vis à épaulement, de boulon précontraint, de soudure ou de plaque locale.

## 3. Géométrie utilisée

- Voile transversal : 12 × 16 mm ; portée simple modélisée 68 mm ; appuis idéalisés au niveau des goussets.
- Nez de contact : 6,5 × 1,8 mm sur 56 mm de largeur de patin.
- 2 vis ISO 7379 DS6,5 / M5 ; cas de partage égal et cas défavorable où une seule vis prend toute la charge.
- Épaulement min de calcul6,451 mm ; levier approximatif4,75 mm pour la flexion à travers la patte de 9,5 mm.
- Joues externes :22 ×24 ×12 mm ; excentration de la charge au plan du cordon côté RHS16,75 mm.
- Soudure périphérique de joue : gorge efficace hypothétique2,0 mm pour une sensibilité, non sélectionnée.
- Taraudage : M5×0,8, engagement nominal9,5 mm ; précharge de sensibilité =50 % de la charge d'épreuve M5 classe12.9, soit6 900 N. Cette valeur n'est pas un couple de serrage recommandé.

## 4. Résultats au scénario haut 2,176 kN

| Élément / contrôle | Résultat | Comparateur | Utilisation |
|---|---:|---:|---:|
| Voile12×16, charge ponctuelle au milieu | 96,3 MPa | 177,5 MPa | 54,3 % |
| Vis à épaulement, une seule prend toute charge, interaction cisaillement/flexion simplifiée | 408,7 MPa | 550 MPa | 74,3 % |
| Joue12 mm, charge totale sur une joue, direct + flexion | 70,8 MPa | 177,5 MPa | 39,9 % |
| Groupe de soudure périphérique, gorge hypothétique2 mm | 29,0 MPa | 102,5 MPa | 28,3 % |
| Interface voile/gousset, cisaillement moyen | 11,3 MPa | 102,5 MPa | 11,1 % |
| Interface gousset/patte, cisaillement moyen | 10,9 MPa | 102,5 MPa | 10,6 % |
| Filet M5 classe12.9, flexion/cisaillement combinés sur épaulement | inclus ci-dessus | premier ordre | aucune qualification |
| Filet M5 dans joue S355, précharge6 900 N | 52,9 MPa moyenne sur aire filet estimée | 102,5 MPa | 51,6 % |

La pression moyenne de contact estimée sur le patin vaut **21,6 MPa** au scénario haut (12,2 MPa dans la base1,229 kN). Aucun admissible ni utilisation ne sont donnés, car le candidat iglide G n'est pas qualifié pour cette géométrie de patin plat. L'absence d'échec sur les 35 autres contrôles ne permet donc pas de conclure que l'ensemble est sûr.

## 5. Résultat et limites

Le rapport JSON présente37 lignes :35 sous leur comparateur de dépistage et2 sans admissible (pression polymère dans les deux scénarios). Aucun calcul de dépistage avec comparateur ne dépasse1,0. Les calculs du voile et des vis à épaulement restent très simplifiés : charge ponctuelle, poutre simplement appuyée, levier de vis, répartition d'effort, filetage, contact, soudure et contraintes locales ne sont pas modélisés en détail.

Le groupe de soudure est seulement une sensibilité ; paroi RHS4,5mm, préparation, code, déformations et fatigue ne sont pas vérifiés. Les interfaces voile/goussets sont des zones de transfert moyennées, pas une définition de soudures. Aucun WPS/PQR, FEA, analyse de fatigue, essai de preuve, prototype, vibration/endurance ou essai véhicule n'est inclus.

**Décision :** la V7 est une architecture candidate nettement plus crédible que la barre V6 au niveau du dépistage de poutre, mais elle reste non qualifiée. La poussée réelle de l'actionneur et sa limite de blocage doivent être établies avant dimensionnement final. Les nuances, vis, soudures, détails de taraudage et contact polymère doivent être confirmés et testés.

Aucune fabrication ni utilisation pour lever un véhicule n'est autorisée par cette étude.

## 6. Fichiers

- Script : `simulation/experiments/mechanical-design/front_arm_v7_keeper_strength_screen_v1.py`
- JSON : `simulation/results/front_arm_v7_keeper_strength_screen_v1.json`
- CSV : `simulation/results/front_arm_v7_keeper_strength_screen_v1.csv`
- CAO V7 : `docs/mechanical/front-arm-v7-structural-keeper-concept.md`

## Addendum — révision de l'hypothèse de soudure de joue (14 décembre 2026)

Le résultat de 29,0 MPa de la ligne « groupe de soudure périphérique » ci-dessus utilisait un périmètre théorique de 22 × 24 mm. La revue géométrique séparée montre que le recouvrement sur le flanc plat du RHS n'est que de 22 × 7 mm ; le toit du RHS est absent de la coupe et sa contribution ne peut pas être créditée. Le résultat de 29,0 MPa ne doit donc pas être lu comme la capacité de la liaison réelle. Le nouveau rapport `front_arm_v7_rhs_cheek_attachment_screen_v1.json` détaille un groupe théorique 22 × 7 mm, avec indicateur d'interaction 97,0 MPa au scénario haut, sans admissible ni verdict code. La V8 introduit une selle en U et un recouvrement latéral de 26 mm, mais sa soudure et la paroi locale restent non qualifiées.
