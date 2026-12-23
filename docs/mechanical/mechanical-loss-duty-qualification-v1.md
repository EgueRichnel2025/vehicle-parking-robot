<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Qualification préliminaire des pertes et du cycle — v1

Date : 2026-12-10
Périmètre : une cassette de roue, deux vis TR24×5, réduction candidate 2:1.

## 1. Objectif et statut

Cette étude isole l'effet des coefficients d'amortissement du modèle et explore des fréquences d'utilisation. Elle ne mesure pas les pertes réelles du mécanisme et ne constitue pas une validation thermique moteur. Le coefficient de damping des vis de 0,02 N·m·s/rad est un paramètre numérique non calibré.

## 2. Pertes identifiées dans le modèle

| Élément | Paramètre MJCF | Interprétation |
|---|---:|---|
| Rotation de chaque vis | 0,02 N·m·s/rad | Non calibré ; domine potentiellement le couple |
| Translation de chaque cale | 2 N·s/m | Amortissement numérique non mesuré |
| Frottement sec de chaque cale | 5 N | Paramètre numérique non mesuré |
| Rotation de chaque galet suiveur | 0,015 N·m·s/rad | Non calibré |
| Rotation des six rouleaux porteurs | 0,015 N·m·s/rad chacun | Non calibré |
| Frottement de filetage | μ=0,12 et géométrie supposée | Hypothèse analytique, non mesurée |
| Rendement réducteur + distribution | 85 % | Cible hypothétique, à confirmer |

La résistance linéaire de cale seule est faible dans le modèle : 5 N de frictionloss correspondent à environ 0,004 N·m à l'arbre de vis via le pas de 5 mm. Cela ne prouve pas que le guidage réel aura une perte aussi faible.

## 3. Sensibilité au damping des vis

Le script balaye c = 0 ; 0,002 ; 0,005 ; 0,01 ; 0,02 N·m·s/rad. À 640,38 tr/min, la contribution visqueuse vaut c·ω par vis.

| c (N·m·s/rad) | Couple pic vis estimé (N·m) | Couple sortie paire avec SF=2 (N·m) | Couple pic moteur 2:1, η=85 % (N·m) | Puissance crête correspondante approx. |
|---:|---:|---:|---:|---:|
| 0 | 0,965 | 3,86 | 2,27 | 305 W |
| 0,002 | 1,099 | 4,40 | 2,59 | 348 W |
| 0,005 | 1,300 | 5,20 | 3,06 | 411 W |
| 0,010 | 1,636 | 6,54 | 3,85 | 517 W |
| 0,020 | 2,306 | 9,22 | 5,43 | 728 W |

Les valeurs ajoutent de manière conservative couple de charge pic, inertie vis et couple visqueux de pointe. Elles combinent des maxima qui ne coïncident pas forcément dans le temps. Elles sont des enveloppes de sensibilité, pas des mesures.

## 4. Exploration du cycle de service

Hypothèse de scénario : 8 s de montée + 8 s de descente, cycle total de 23 s ; moteur supposé désactivé pendant le maintien verrouillé et les périodes d'attente. Les nombres de cycles/h explorés sont 1, 2, 4, 6, 10, 20 et 40.

À 10 cycles/h, le temps moteur actif représente environ 4,44 % de l'heure ; à 40 cycles/h, environ 17,78 %. Le couple RMS estimé à l'heure pour la réduction 2:1 varie notamment :
- c=0 : 0,173 N·m à 10 cycles/h ; 0,347 N·m à 40 cycles/h ;
- c=0,02 : 0,407 N·m à 10 cycles/h ; 0,815 N·m à 40 cycles/h.

Ce RMS est un indicateur simplifié : charge de filetage moyenne constante, profil smoothstep pour la composante visqueuse, descente assimilée à une durée active équivalente et aucun couple de maintien moteur. Il ne remplace pas le calcul RMS à partir d'un profil couple-vitesse mesuré, ni le modèle thermique du constructeur. Si le moteur doit tenir la charge pendant le verrouillage, ces résultats ne s'appliquent pas.

## 5. Décisions et points bloquants

1. Ne pas retenir 0,02 N·m·s/rad comme perte physique sans essai ou fiche de palier.
2. Ne pas valider définitivement le moteur 500 W : il passe l'enveloppe c=0 mais pas les cas de pertes supérieures.
3. Mesurer séparément le couple de démarrage et de rotation à vide de la vis assemblée avec écrou, paliers et lubrification.
4. Mesurer les pertes du guidage cale et des galets sous charge, idéalement par effort linéaire et vitesse.
5. Définir le profil d'usage : cycles/h en pointe, cycles/jour, durée de maintien, température ambiante, temps de repos.
6. Obtenir courbes moteur/variateur/réducteur : couple continu, couple de pointe et durée admissible, vitesse, inertie rotor, limites thermiques et rendement.
7. Confirmer la stratégie de maintien mécanique et de descente en perte d'alimentation ; ne pas compter sur le couple moteur comme frein de sécurité.

## 6. Fichiers générés

- simulation/experiments/mechanical-design/mechanical_loss_duty_sweep_v1.py
- simulation/results/mechanical_loss_duty_sweep_v1.csv (35 cas)
- simulation/results/mechanical_loss_duty_sweep_v1.json
- docs/mechanical/mechanical-loss-duty-qualification-v1.md

Un profil cinématique de référence à 100 Hz (smoothstep cubique historique et comparaison quintique) est disponible dans simulation/results/tr24x5_operating_cycle_v1/. Les couples, courants, états de frein/verrou et températures restent non renseignés ; il ne s’agit pas d’un cycle mesuré ou d’un fichier de charge NCP.

Conclusion : la sensibilité numérique et le premier balayage de cycle sont terminés. La qualification des pertes réelles et le dimensionnement thermique restent ouverts ; aucun moteur commercial n'est sélectionné.
