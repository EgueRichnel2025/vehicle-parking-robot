# Compact V2 Mecanum — écran des retenues aux extrémités des axes traversants V1

**Date :** 30 décembre 2026  
**Statut :** `STANDARD_RETENTION_HARDWARE_SCREEN_COMPLETE_CARRIER_SEAT_AND_STRUCTURAL_RELEASE_BLOCKED`  
**Périmètre :** comparaison de deux familles normalisées de retenue extérieure sur les 72 axes continus et les 144 extrémités du candidat de porte-roue commun PR #36.  
**Décision :** aucune des deux familles examinées n'est compatible comme solution complète avec la géométrie actuelle. Le dépassement axial est insuffisant ou inégal selon les extrémités et la surface extérieure du porte-roue est oblique à l'axe. Il faut redéfinir le siège de retenue et la longueur d'axe avant de sélectionner une pièce.

## 1. Références et méthode

L'audit ouvre en lecture seule la scène `compact_v2_mecanum_through_pin_carrier_screen_v1.blend` et relit les rapports de l'écran des porte-roues et des sites de pin. La scène candidate n'est pas enregistrée ni modifiée. Les empreintes SHA-256 de la scène et des rapports sources sont inscrites dans le rapport JSON.

Deux familles sont comparées à partir de leurs tables dimensionnelles :

| Famille | Dimensions de la table utilisées | Besoin axial simplifié utilisé dans cet écran |
|---|---|---:|
| Bague extérieure DIN 471, taille arbre 8 | arbre nominal 8 mm ; diamètre au fond de gorge 7,6 mm ; largeur de gorge `m = 0,9 mm` ; distance minimale de rive `n = 0,6 mm` ; épaisseur de bague 0,8 mm ; diamètre extérieur maximal monté 14,7 mm | `m + n = 1,50 mm` |
| Rondelle d'arrêt DIN 6799, taille 6 | plage de diamètre d'arbre 7–9 mm ; diamètre au fond de gorge 6 mm ; largeur de gorge `m = 0,74 mm` ; distance minimale de rive `n = 1,2 mm` ; épaisseur 0,7 mm ; diamètre extérieur maximal 12,3 mm | `m + n = 1,94 mm` |

Sources dimensionnelles consultées :

- DIN 471 taille 8 : [Fabory — retaining ring DIN 471](https://www.fabory.com/en/retaining-ring-din-471-steel-spring-steel/c/010101) et [Westfield Fasteners — DIN 471](https://www.westfieldfasteners.co.uk/Standards/Circlips/DIN471.html).
- DIN 6799 taille 6 : [Springmakers — tableau DIN 6799 (PDF)](https://www.springmakers.net/img/cms/CIRCLIPS%20DIN%206799_en.pdf).

Le critère `m+n` représente uniquement un filtre géométrique axial simplifié : largeur de gorge plus distance minimale entre gorge et extrémité. Il ne remplace pas le plan contrôlé du fabricant et n'inclut pas la chaîne de tolérances, les chanfreins, le dégagement de montage, la déflexion de la bague ni la marge d'accès de l'outil.

L'audit évalue les **144** extrémités, et non quelques pins représentatifs. Pour l'appui, 24 rayons BVH par extrémité partent juste à l'extérieur du bout d'axe et traversent vers l'intérieur le maillage réel du porte-axe, à un rayon de 5,5 mm autour de l'axe. L'angle entre la normale de chaque face rencontrée et l'axe est mesuré. Cela reste un échantillonnage de maillages proxy, pas une mesure de portée usinée.

## 2. Enveloppe réellement disponible

| Paramètre | Valeur issue du candidat |
|---|---:|
| Axes continus | 72 |
| Extrémités examinées | 144 |
| Porte-roues latéraux communs | 16 |
| Diamètre des axes proxy | 7,888637–7,889192 mm |
| Longueur des axes proxy | 71,131908–71,140678 mm |
| Dépassement minimal au-delà de la face extérieure | 0,730017 mm |
| Dépassement maximal | 1,703954 mm |
| Dépassement moyen | 1,213499 mm |

Les axes sont des cylindres de démonstration sans gorge, filetage, épaulement ni tête. Le diamètre nominal d'environ 7,889 mm est proche de 8 mm, mais aucune tolérance de diamètre, dureté, rugosité ou spécification matière n'est attachée à cette géométrie.

## 3. Résultat de compatibilité axiale

### DIN 471 — circlip extérieur taille 8

Le seuil simplifié `m+n = 1,50 mm` est atteint par **48 extrémités sur 144** seulement. Au niveau des 72 axes, le résultat est plus contraignant :

- 0 axe a ses deux extrémités au-dessus du seuil ;
- 48 axes n'ont qu'une seule extrémité au-dessus du seuil ;
- 24 axes n'ont aucune extrémité au-dessus du seuil.

Une rallonge uniforme d'au moins **0,770 mm** serait nécessaire pour faire atteindre le seuil simplifié à l'extrémité la plus courte. Cette valeur ne comprend aucune marge de tolérance ou d'installation. De plus, le diamètre de référence DIN 471 est nominalement 8 mm avec une gorge de fond Ø7,6 mm ; le pin proxy actuel n'a ni diamètre fini qualifié ni gorge correspondante. On ne peut donc pas déclarer le circlip dimensionnellement compatible sur la seule base de son dépassement.

### DIN 6799 — rondelle d'arrêt taille 6

Le seuil simplifié `m+n = 1,94 mm` n'est atteint par **aucune des 144 extrémités**. Les 72 axes échouent donc aux deux extrémités. L'extension supplémentaire minimale pour atteindre ce seul seuil sur l'extrémité la plus courte serait de **1,210 mm**, sans marge de tolérance ni d'assemblage.

Le diamètre d'axe mesuré entre dans la plage nominale de 7–9 mm de cette taille, mais la rondelle exige toujours une gorge Ø6 mm, absente du modèle. Ce résultat ne constitue donc pas une sélection de DIN 6799.

### Comparaison

| Critère | DIN 471 taille 8 | DIN 6799 taille 6 |
|---|---:|---:|
| Seuil axial simplifié | 1,50 mm | 1,94 mm |
| Extrémités actuelles qui passent | 48 / 144 | 0 / 144 |
| Axes avec deux extrémités qui passent | 0 / 72 | 0 / 72 |
| Extension minimale au pire site pour atteindre le seuil | 0,770 mm | 1,210 mm |
| Gorge nécessaire absente | Ø7,6 mm | Ø6,0 mm |
| Compatible comme ensemble complet avec le modèle actuel | **Non** | **Non** |

## 4. Géométrie de la portée extérieure

Le simple dépassement axial ne suffit pas. Une bague ou rondelle d'arrêt posée sur un arbre attend une face d'appui correctement orientée, normale à l'axe, pour que la réaction axiale soit reprise sans contact oblique ou localisé.

Le balayage des 144 extrémités donne :

- 144/144 extrémités avec les 24 rayons radiaux touchant le maillage extérieur du porte-axe ;
- angle médian par extrémité entre la normale locale de surface et l'axe : **44,99991° à 45,00073°** ;
- médiane globale des médianes : **45,00004°**.

La face extérieure actuelle est donc oblique d'environ 45° par rapport au plan d'appui qu'exigerait une retenue plane normale à l'axe. Le maillage est en outre irrégulier autour de certains points : les valeurs extrêmes des rayons rencontrent des arêtes ou surfaces locales différentes. Il n'existe pas encore de siège annulaire coaxial usiné ou modélisé pour porter le circlip/la rondelle.

À titre d'illustration seulement, si l'on prolongeait un plan idéal incliné à 45° sur le diamètre extérieur catalogue maximal, le décalage axial bord-à-bord serait d'environ **10,39 mm** pour le diamètre 14,7 mm du DIN 471, et **8,70 mm** pour le diamètre 12,3 mm du DIN 6799. Ce n'est pas une profondeur d'usinage calculée : c'est l'indication que le contact plan standard ne peut pas être supposé sur la face actuelle.

## 5. Décision et prochaine conception

Les deux options sont rejetées comme retenues prêtes à intégrer. Le modèle actuel n'offre ni une longueur suffisante et uniforme ni une portée adaptée. Il ne faut pas masquer ce problème en plaçant artificiellement une bague inclinée ou en choisissant une longueur d'axe arbitraire.

La prochaine itération doit d'abord concevoir, dans le porte-roue commun, une **portée annulaire coaxiale et normale à chaque axe** (ou une architecture dédiée de siège qui fournisse un appui axial démontrable). Après définition de cette portée, le diamètre fini, la gorge, la longueur saillante et la pièce réelle devront être repris à partir d'un plan fournisseur contrôlé. Il faudra ensuite vérifier l'accès des pinces/outils et les trajectoires de montage et de dépose sur le véhicule entier, ainsi que les 144 sites.

La retenue axiale du pin ne ferme toujours pas la retenue de la bague dans le galet ni la reprise de poussée axiale galet/bague vers le support. Ces interfaces doivent rester étudiées séparément.

## 6. Limites et autorisations

- Les diamètres, faces et porte-roues sont des proxies CAO ; aucun processus d'usinage ni état de surface n'est spécifié.
- Le filtre `m+n` est un minimum géométrique simplifié, non une tolérance de montage certifiée.
- Les rayons BVH examinent les surfaces du maillage et ne démontrent ni planéité, ni aire de contact, ni pression, ni résistance du siège.
- L'accès d'un outil, l'installation/retrait, les dégagements à l'échelle du véhicule, les mouvements de suspension, les tolérances et la déflexion ne sont pas encore contrôlés.
- Aucune charge axiale mesurée, limite matière, contrainte de gorge/filetage, durée de fatigue, FEA ou validation physique n'est disponible.
- Aucun circlip, rondelle d'arrêt, gorge, filetage, longueur d'axe, matière, ajustement ou système de poussée n'est sélectionné.

**`ROB-02` et `MOB-01` restent `BLOCKED`.** Aucun lancement de mobilité chargée, aucune libération structurelle ou de fabrication n'est autorisé par cet écran.

## 7. Reproduction et artefacts

Depuis la racine du dépôt :

```bash
/snap/bin/blender -b -t 2 --python simulation/experiments/mechanical-design/audit_compact_v2_mecanum_through_pin_end_retainer_screen_v1.py
python3 -m pytest -q tests/test_mecanum_through_pin_end_retainer_screen_v1.py
```

- Audit : `simulation/experiments/mechanical-design/audit_compact_v2_mecanum_through_pin_end_retainer_screen_v1.py`
- Rapport : `simulation/results/compact_v2_mecanum_through_pin_end_retainer_screen_v1.json`
- Scène source candidate, ouverte en lecture seule : `cad/assemblies/vehicle-robot/elantra_se_2025_compact_v2/compact_v2_mecanum_through_pin_carrier_screen_v1.blend`
- Rapport source des pins : `simulation/results/compact_v2_mecanum_through_pin_carrier_screen_v1.json`
