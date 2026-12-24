# TR24x5 V3 — actions partielles aux pieds des vis et de l'arbre moteur

## Objet

Ce calcul propage les 384 scénarios signés du registre V4 des engrenages vers les paliers des deux vis TR24x5 et de l'arbre d'entrée moteur. Il complète l'étude précédente de l'arbre transversal, sans convertir les résultats en torseurs complets de liaison.

## Repères et géométrie reprise

Repère mécanique du module V3 : X transversal (axe de l'arbre transversal), Y axial des vis et de l'arbre moteur, Z vertical dans le modèle poutre.

| Sous-ensemble | Appuis Y (mm) | Position engrenage (mm) | Pieds concernés |
|---|---:|---:|---|
| Chaque vis | -326, -312, 240 | -263 | 7204 DB/O commun + NU204 flottant |
| Arbre d'entrée moteur | -366, -312 | -263 | 6204 localisant + NU204 flottant |

Les deux 7204 de chaque vis sont espacés de 14 mm et reposent sur un pied commun centré à Y=-319 mm. L'arbre moteur est pris à Ø20 mm d'après le constructeur de la géométrie détaillée. La vis utilise un diamètre de rigidité simplifié de 18,5 mm ; le diamètre 24 mm ne sert qu'à la masse supérieure de la zone filetée.

## Méthode

Les charges aux engrenages accouplés sont opposées (action-réaction) à partir des composantes signées V4 :

- vis : l'effort axial du pignon de l'arbre transversal devient une composante radiale X sur la roue de vis ; l'effort tangentiel devient Z ; la composante radiale du pignon devient une composante axiale Y sur la vis ;
- moteur : le même principe est appliqué au couple central 20/20 ; le signe axial du grand engrenage central est développé selon ses deux alternatives V4.

Les réactions radiales sont obtenues par poutres Euler-Bernoulli multi-appuis, translations bloquées aux paliers et rotations libres. La pesanteur du seul arbre est incluse dans le plan Z. Le modèle n'intègre pas les masses de carters, roues dentées, accouplements ou retenues.

Pour le pied commun 7204 de chaque vis, les deux réactions radiales sont réduites au centre du pied. Le moment inclut uniquement le couple créé par les 14 mm d'écartement des deux rangées. Le transfert entre axe du roulement et surface réelle de contact du pied n'est pas modélisé.

La poussée axiale statique de vis est aussi conservée comme référence indépendante : réaction verticale du suiveur × tan(8°), selon le modèle réduit source. Elle n'est pas combinée à la composante axiale de l'engrènement : les directions et la politique de facteur dynamique/service ne sont pas résolues.

## Résumé des enveloppes calculées

Les magnitudes radiales ci-dessous couvrent toutes les orientations V4, répartitions de couple, sensibilités de frottement et sens de marche. Elles ne sont pas des charges de dimensionnement approuvées.

| Pied | Minimum radial | Maximum radial |
|---|---:|---:|
| Vis 1 — pied commun 7204 | 14,40 N | 252,57 N |
| Vis 1 — NU204 flottant | 4,51 N | 10,97 N |
| Vis 2 — pied commun 7204 | 26,07 N | 286,43 N |
| Vis 2 — NU204 flottant | 4,06 N | 11,42 N |
| Entrée moteur — 6204 localisant | 76,10 N | 222,95 N |
| Entrée moteur — NU204 flottant | 161,70 N | 466,91 N |

Ces minima/maxima sont des enveloppes calculées sur les scénarios énumérés ; les composantes et signes individuels sont conservés dans le CSV et le JSON. Le minimum radial faible d'un palier flottant n'est pas une vérification de charge minimale ou de durée de vie.

## Référence de poussée axiale des vis

Le modèle réduit de coin donne, sans facteur dynamique supplémentaire :

- charge verticale du suiveur × tan(8°) par vis ;
- la valeur dépend du scénario d'excentricité et des coefficients de frottement gauche/droite ;
- elle reste une référence statique, non combinée avec l'effort axial d'engrènement et non distribuée entre les deux rangées 7204.

## Limites et autorisations

- Les 384 scénarios V4 restent des alternatives, et aucun sens de contact physique unique n'est sélectionné.
- La géométrie des engrenages reste une enveloppe conique sans dents, jeu, contact ni ligne d'action qualifiée.
- La répartition des charges entre les deux roulements DB/O n'est pas calculée.
- La poussée statique de coin n'inclut pas de facteur dynamique additionnel et n'est pas fusionnée aux efforts d'engrènement.
- Le 6204 moteur ne reçoit une composante axiale que sous l'hypothèse de sa fonction localisatrice ; épaulements, retenues, ajustements et contacts ne sont pas définis.
- Les moments dus au décalage entre axe du roulement et plan de fixation du pied, la compliance des logements et la pression de contact sont omis.
- Aucun assemblage vissé/soudé, précharge, frottement de contact ou matériau certifié n'est défini.

Le résultat est un ensemble d'actions partielles issues d'un écran poutre. Il ne constitue pas un torseur complet à six composantes et n'autorise ni le dimensionnement des assemblages ni la FEA locale de la plaque.
