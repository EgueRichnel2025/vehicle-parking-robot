# Compact V2 — synthèse M6 de retenue axiale et d'accès outil

**Date :** 28 décembre 2026  
**Statut général :** `SCREENING_BUNDLE_COMPLETE_DESIGN_RELEASE_BLOCKED`  
**Tâche :** `ROB-02` — `BLOCKED`

Ce document regroupe les contrôles récents autour du capuchon de retenue axiale, de la vis M6 et de l'accès par clé six pans sur les huit coins Mecanum. Il sert de point d'entrée pour les reprises ultérieures. Les valeurs ci-dessous sont des écrans géométriques ou paramétriques ; elles ne constituent pas une libération mécanique.

## 1. Scènes et préservation des sources

| Variante | Objet du contrôle | Statut |
|---|---|---|
| V3 | perçage axial Ø5, profondeur droite 13,2 mm, 3,2 mm de réserve au-delà de 10 mm d'engagement visé | scène candidate distincte |
| V4 | enveloppe maximale de tête M6 ISO 7380-1, Ø10,5 × 3,3 mm, empreinte hexagonale proxy | scène candidate distincte |

Les scènes sources antérieures demeurent inchangées. L'enveloppe V4 est une représentation géométrique de tête maximale, pas le profil bombé d'une vis fabricant. Aucun fichier source de la plateforme n'a été remplacé.

## 2. Filetage et retenue axiale

Le pré-écran M6 × 1 utilise des aires de cisaillement idéalisées de 121,91 mm² pour le filetage intérieur et 86,46 mm² pour le filet extérieur à 10 mm. Il s'agit d'un calcul géométrique exploratoire fondé sur une forme de filet parallèle ; les filets réels ne sont pas modélisés. Le groupe normal de longueur d'engagement M6 × 1 consulté dans ISO 965-2 est 3–9 mm : la cible de 10 mm dépasse ce groupe normal et impose de justifier le groupe long, la tolérance et le contrôle par calibres adaptés.

Les scénarios de précharge de 70 % des charges de preuve M6 sont uniquement des sensibilités : 8,12 kN (8.8), 11,69 kN (10.9) et 13,65 kN (12.9). Les couples dérivés avec `T = KFd` et `K = 0,15–0,25` ne sont pas des consignes de serrage. Aucune classe de vis, lubrification, revêtement, couple, précharge ou procédé de taraudage n'est choisi.

Les benchmarks de résistance de l'arbre S235-like/S355-like/S460-like/S690-like ne décrivent pas l'arbre de la plateforme : le matériau et le traitement thermique de l'arbre réel restent inconnus. La capacité d'arrachement n'est donc pas approuvée.

## 3. Tête M6 et contact du capuchon

L'ancien proxy cylindrique Ø10 × 4 mm ne reproduit pas la géométrie normalisée d'une tête bouton M6 ISO 7380-1. La face d'appui minimale de référence `dw,min = 9,26 mm`, combinée au passage central Ø6,5 mm, donne une aire annulaire projetée de **34,1629 mm²**, contre 45,3567 mm² calculés auparavant avec le diamètre extérieur complet.

À titre de sensibilité, la pression moyenne projetée vaut 58,54 MPa à 2 kN et 146,36 MPa à 5 kN hypothétiques. Ce sont des moyennes géométriques idéalisées, pas des pressions locales ni des admissibles matériau. ISO 7380-1 indique également une chargeabilité réduite de tête ; cette relation ne constitue pas une charge de preuve ou une précharge admissible.

## 4. Dégagement nominal de la V4

Le capuchon et la tête M6 de la V4 ont été contrôlés sur les huit coins contre les maillages du châssis, les enveloppes de réducteur/contrôleur, les pièces adjacentes et les keep-outs de sous-caisse disponibles :

- 64 paires candidates examinées par booléen Blender Exact ;
- zéro intersection positive au seuil 10⁻⁶ mm³ ;
- proximité sommet-surface échantillonnée minimale : 3,506 mm pour le capuchon et 8,695 mm pour la vis.

Le contrôle est limité à la pose nominale et aux proxies enregistrés. Il ne couvre pas les mouvements de suspension/roue, les tolérances, les déformations, une CAO OEM complète ou l'accès réel de l'outil.

## 5. Accès à la clé L ISO 2936

La clé AF4 est cadrée par ISO 2936:2014 : AF 3,95–4,00 mm, sur-coins maximum 4,53 mm, branche longue standard 74 mm (minimum 70 mm), petite branche 29 mm (minimum 27 mm), rayon intérieur minimal `r = s = 4 mm` et angle `90° +2°/−1°`.

| Modèle d'accès | Cas | Booléens Exact | Intersections positives | Proximité BVH minimale |
|---|---:|---:|---:|---:|
| Enveloppe L circulaire, 90° | 48 | 78 | 0 | 1,942 mm |
| Enveloppe L circulaire, 89°/90°/92° | 144 | 234 | 0 | 1,752 mm |
| Enveloppe L polygonale 12 sommets, 89°/90°/92° | 144 | 234 | 0 | 1,751 mm |

Le profil polygonal est construit pour respecter AFmax 4,00 mm et sur-coins max 4,53 mm. Il est plus précis que le tube circulaire, mais n'est toujours pas un profil fournisseur : rayon réel des coins, chanfreins et tolérances combinées ne sont pas spécifiés. Les distances BVH sont des mesures échantillonnées entre sommets et triangles, pas des minima analytiques continus.

## 6. Ajustement dans l'empreinte M6 et budget de centrage

La comparaison worst-case combine AFmax de clé 4,000 mm avec AFmin d'empreinte 4,020 mm, soit seulement **0,010 mm par face** lorsque la clé est parfaitement centrée et orientée. Le profil polygonal proxy atteint le contact à environ **0,5438°** de désalignement relatif.

| Désalignement relatif | Décalage radial garanti dans toute direction (borne conservative) |
|---:|---:|
| 0° | 0,01000 mm |
| 0,25° | 0,00538 mm |
| 0,50° | 0,00080 mm |
| 0,75° | aucun : interférence même centré |

Angle et décentrage sont couplés : la marge de translation se réduit quand l'erreur angulaire augmente. Ces chiffres sont issus d'une section polygonale proxy, non d'une mesure sur une clé et une vis de série. Ils ne définissent pas une tolérance d'assemblage.

## 7. Décision et autorisations

Les contrôles actuels montrent qu'une enveloppe de clé L géométrique peut passer dans les proxies du véhicule, y compris les angles de coude ISO, et que les enveloppes de tête M6 ne présentent pas d'intersection volumique nominale. Cependant :

- `tool_access_accepted = false` ;
- `fastener_product_selected = false` ;
- `preload_or_torque_selected = false` ;
- `shaft_material_selected = false` ;
- `thread_gauging_validated = false` ;
- `structural_release = false` ;
- `manufacturing_release = false` ;
- `loaded_operation = false`.

**ROB-02 reste `BLOCKED`.** Aucun essai chargé, fabrication ni mouvement du robot ne doit être déduit de ces écrans.

## 8. Entrées indispensables pour lever le blocage

1. Dessin constructeur du motoréducteur et de son arbre de sortie : nuance, dureté, traitement, diamètre, épaulement, limites de perçage/taraudage axial et effort axial admissible.
2. Référence commerciale complète de vis M6, classe mécanique marquée, géométrie de tête, revêtement/lubrification et fiche dimensionnelle réelle de l'empreinte.
3. Processus de taraudage et longueur de filet pleinement formé, groupe de tolérance d'engagement long, calibres GO/NO-GO et contrôle de profondeur.
4. Référence et dessin de la clé AF4 réellement disponible, avec profil des coins, tolérances et géométrie du coude.
5. Matériaux et traitements du capuchon et des composants en contact ; cas de charge axial réels, chocs, vibrations, fatigue, précharge à conserver et mode de blocage.
6. CAO réelle de l'environnement véhicule et essai physique d'insertion/maintenance, puis essai couple–tension et essais instrumentés sécurisés.

## 9. Répertoire des preuves

### Filetage, précharge et géométrie de tête
- `docs/mechanical/compact-v2-mecanum-m6-thread-strip-preload-screen-v1.md`
- `docs/mechanical/compact-v2-mecanum-iso7380-m6-head-screen-v1.md`
- `docs/mechanical/compact-v2-mecanum-iso7380-m6-head-envelope-clearance-v4.md`

### Dégagements et accès L-key
- `docs/mechanical/compact-v2-mecanum-iso2936-actual-l-key-access-v1.md`
- `docs/mechanical/compact-v2-mecanum-iso2936-l-key-bend-angle-tolerance-v1.md`
- `docs/mechanical/compact-v2-mecanum-iso2936-l-key-polygon-section-tolerance-v1.md`
- `docs/mechanical/compact-v2-mecanum-iso2936-key-hex-socket-alignment-v1.md`
- `docs/mechanical/compact-v2-mecanum-iso2936-key-socket-combined-alignment-budget-v1.md`
- `docs/mechanical/compact-v2-mecanum-iso7380-m6-tool-access-v1.md`

### Registre et journal
- `docs/project/project-task-register-v1.csv` — ligne `ROB-02`.
- `logs/engineering-log.md` — entrées datées du 28 décembre 2026.
