<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# Supervision du levage et injection de défauts — v1

Date : 10 décembre 2026

## Objectif

Vérifier la logique de coordination des quatre cassettes de levage et démontrer que les défauts simulés retirent l'autorisation de déplacement. Il s'agit d'un banc d'essai logiciel déterministe, pas d'un contrôleur certifié ni d'un essai matériel.

## Fonctionnement de la surveillance

Le contrôleur src/control/lift_supervisor.py orchestre les états IDLE, DEPLOY, CONTACT, LIFT, VERIFY, LOCK, READY et FAULT.

Pendant la levée, il contrôle à chaque pas :
- validité de chaque capteur de hauteur et de charge ;
- plage de hauteur plausible (-1 à 45 mm pour une cible de 40 mm) ;
- vitesse apparente de variation (limite de plausibilité 8 mm/s, avec marge d'échantillonnage) ;
- contact sous les quatre pneus ;
- charges (fenêtre d'essai 500 à 9 000 N) ;
- écart de hauteur entre les quatre cassettes (tolérance 1 mm) ;
- progression individuelle de chaque module (seuil 0,05 mm par pas, délai de blocage 0,6 s).

En état READY, la perte d'un signal de verrouillage ou un écart de hauteur hors tolérance provoque également FAULT. L'autorisation de déplacement est alors retirée. Les quatre axes reçoivent une commande d'arrêt et les commandes de frein de maintien restent actives. Les commandes de verrouillage déjà engagées ne sont pas annulées par la fonction de défaut.

## Scénarios et résultats

Simulation au pas de 0,1 s ; levée nominale à 5 mm/s ; cible 40 mm.

| Scénario | Résultat | Détection |
|---|---|---|
| Nominal | READY à 12,5 s ; déplacement autorisé | Quatre hauteurs cohérentes et quatre verrous confirmés |
| FL ralenti à 2 mm/s | FAULT à 3,9 s ; écart 1,2 mm ; déplacement interdit | Désynchronisation en cours de levage |
| FR bloqué, autres à 5 mm/s | FAULT à 3,8 s ; écart 1,5 mm | Désynchronisation rapide |
| FR bloqué, autres à 1 mm/s | FAULT à 4,1 s ; écart 0,6 mm | Absence de progression FR après 0,6 s |
| Capteur FR invalide | FAULT à 3,6 s | Drapeau de validité du capteur |
| Saut du capteur FR de 8 mm en 0,1 s | FAULT à 3,6 s | Variation supérieure à la limite de plausibilité |
| Signal de verrou RR perdu après READY | FAULT ; déplacement interdit | Perte du verrouillage confirmé |

Les scénarios de défaut passent les assertions du banc : drive_permit=false, les quatre axes reçoivent stop=true et les quatre commandes de frein de maintien restent actives.

## Pourquoi deux tests de blocage ?

Lorsqu'un axe est complètement arrêté et que les autres continuent à 5 mm/s, l'écart de hauteur dépasse 1 mm avant le délai de blocage : la surveillance de synchronisation coupe donc d'abord le mouvement. Pour tester séparément le chien de garde, un second essai ralentit les trois axes non bloqués à 1 mm/s ; l'écart reste alors inférieur à 1 mm et le délai sans progression identifie FR. Les deux protections sont ainsi testées.

## Fichiers produits

- src/control/lift_supervisor.py — superviseur et politique de défaut.
- simulation/experiments/dynamics/lift_fault_injection_v1.py — injection de défauts et assertions.
- simulation/results/lift_fault_injection_v1.csv — traces temporelles.
- simulation/results/lift_fault_injection_summary_v1.json — paramètres, résultats et limites.
- assets/renders/lift_fault_injection_v1.png — graphe d'écart de hauteur.

## Limites et travail restant

Les vitesses, charges, seuils, états de capteurs et défauts sont imposés par le simulateur. Aucun automate n'est connecté à de vrais moteurs ou capteurs. Le modèle ne représente pas les réactions mécaniques, la déformation des pneus, la suspension, les irrégularités du sol, le dimensionnement des freins ni la résistance réelle des verrous. Il faudra encore effectuer l'intégration contrôleur-animation, puis une simulation multibody avec contacts et enfin une validation matérielle avec des sécurités indépendantes. Une sortie READY logicielle n'est pas une autorisation réelle de soulever un véhicule.