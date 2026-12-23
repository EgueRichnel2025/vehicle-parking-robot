<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# TR24×5 — extraction des réactions simultanées aux quatre pieds

**Date :** 23 décembre 2026  
**Statut :** `SIMULTANEOUS_SUPPORT_REACTION_EXTRACTION_ONLY_NO_ANCHOR_DESIGN`  
**Périmètre :** extraction et traçabilité des réactions des quatre points de support du modèle portique 3D existant.

## 1. Base de calcul héritée

La charge verticale appliquée est de **7 063,2 N**, issue du cas de charge historique de 720 kg. Le balayage principal contient trois positions d'excentricité longitudinale (−120, 0 et +120 mm), trois sections candidates pour la traverse, trois pour les montants, trois pour la grille de base et deux conditions idéalisées de pied.

L'extraction conserve uniquement les 162 états à multiplicateur 1,0 (81 `pinned`, 81 `fixed`). Les lignes à 1,5 et 2,0 restent des sensibilités du modèle source et ne sont pas traitées comme des coefficients réglementaires ou des charges de calcul.

Pour chaque état, les quatre vecteurs de réaction complets sont préservés ensemble : forces globales Fx/Fy/Fz et moments globaux Mx/My/Mz. L'export long contient 648 lignes pied/état. La somme des quatre composantes verticales équilibre la charge appliquée dans les 162 états, à une tolérance de 10⁻⁶ N.

## 2. Enveloppes par pied

Les résultats sont symétriques entre les quatre points du modèle et donnent les mêmes étendues par pied dans ce balayage :

| Condition idéalisée | Fz min. | Fz max. | Résultante de force max. | Résultante de moment max. |
|---|---:|---:|---:|---:|
| `pinned` — translations bloquées, rotations libres | 1,315 kN | 2,217 kN | 2,246 kN | 0 N·m par construction |
| `fixed` — six degrés de liberté bloqués | 1,244 kN | 2,287 kN | 2,320 kN | 317,1 N·m |

Les maxima et minima de composantes sont accompagnés de leur identifiant de cas dans le JSON. Ils proviennent parfois de cas différents. **Il ne faut pas assembler les maxima indépendants Fx/Fy/Fz/Mx/My/Mz en un vecteur simultané.** Pour une combinaison cohérente, consulter `simultaneous_cases` dans le JSON ou grouper le CSV sur `case_id`.

Les moments du modèle `fixed` sont les réactions de blocage rotationnel d'un appui parfaitement encastré. Ils ne sont pas directement les efforts d'un groupe d'ancrages. Le cas `pinned` libère les rotations et ne peut donc pas fournir de moment de support.

## 3. Sensibilité transversale distincte

Les 18 cas à excentricité Y (−50, 0 et +50 mm) restent séparés de l'enveloppe principale. Ils ne concernent qu'un jeu de sections de référence et modélisent le déplacement de la ligne d'effort par un couple nodal équivalent, sans bride, siège ni support physique d'actionneur.

Dans ce jeu limité, les réactions verticales par pied s'étendent approximativement de 0,823 à 2,738 kN en `fixed`, et de 0,998 à 2,554 kN en `pinned`. Ces valeurs illustrent la sensibilité au décalage transversal ; elles ne sont pas fusionnées aux 162 cas principaux et ne sont pas des positions de charge mesurées.

## 4. Limites essentielles

- Le modèle est un portique linéaire d'éléments poutres Euler–Bernoulli, avec nœuds d'assemblage parfaitement rigides et appuis ponctuels idéalisés.
- Le poids propre du bâti, la tare, les masses mobiles, les réactions du moteur/réducteur, les frottements et les efforts des vis ne sont pas inclus.
- Les démarrages/arrêts, arrêts d'urgence, blocages, maintenance, manutention et essais de preuve ne sont pas inclus.
- La dalle, le béton, les armatures, les ancrages, les platines, les soudures, les boulons, les cales, les contacts et les éventuelles pertes de contact ne sont pas modélisés.
- Les profils utilisés sont des candidats non sélectionnés. Le matériau et les sections réels ne sont pas confirmés.
- Les réactions verticales non négatives dans ces cas ne prouvent pas qu'un pied réel restera en contact dans tous les scénarios plausibles.

## 5. Décision

L'extraction fournit une base traçable pour poursuivre l'analyse des quatre interfaces, mais elle ne constitue pas une enveloppe de dimensionnement approuvée des ancrages. Aucune architecture de pied, section, platine ou ancre n'est sélectionnée. Aucun perçage, fabrication ou chargement n'est autorisé.

La prochaine porte est d'établir les masses réelles et leurs positions, de définir les scénarios et simultanéités de charge approuvés, puis de réévaluer chaque pied avec les données réelles de dalle et un modèle de contact/liaison revu indépendamment.

## 6. Fichiers et reproduction

- Extracteur : `simulation/experiments/mechanical-design/extract_tr24x5_support_reaction_envelope_v1.py`
- JSON (cas complets et extrema avec provenance) : `simulation/results/tr24x5_support_reaction_envelope_v1/tr24x5_support_reaction_envelope_v1.json`
- CSV simultané (648 lignes) : `simulation/results/tr24x5_support_reaction_envelope_v1/tr24x5_support_reaction_simultaneous_cases_v1.csv`
- Rapport généré : `simulation/results/tr24x5_support_reaction_envelope_v1/tr24x5_support_reaction_envelope_v1.md`
- Tests : `tests/test_tr24x5_support_reaction_envelope_v1.py`
