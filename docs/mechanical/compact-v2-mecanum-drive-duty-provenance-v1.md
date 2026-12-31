# Compact V2 Mecanum — provenance du cycle moteur et séparation du pré-dimensionnement de levage V1

**Date :** 31 décembre 2026  
**Statut :** `MECANUM_DRIVE_DUTY_SIMULATION_ONLY_LIFT_MOTOR_TARGET_NOT_TRANSFERABLE`  
**Décision :** conserver le cycle Mecanum comme résultat logiciel conditionnel. Ne pas transférer la cible moteur 500 W / 1 500 tr/min / 2:1 issue du module de levage à vis TR24×5. Aucun moteur ni réducteur Mecanum n'est sélectionné. `DRV-001`, `DRV-002`, `DRV-003` restent `MISSING`; `ROB-02` et `MOB-01` restent `BLOCKED`.

## 1. Pourquoi ce rapprochement est nécessaire

Le dépôt contient deux familles de calculs moteur distinctes :

1. `simulation/results/mecanum_motor_duty_v1.csv` : conversion idéale des demandes de couple/vitesse des huit roues Mecanum vers un côté moteur, au moyen de rapports et rendements paramétriques ;
2. `docs/mechanical/motor-gearbox-sizing-v1.md` et `simulation/results/motor_gearbox_sizing_v1.json` : pré-dimensionnement d'un moteur qui entraîne **deux vis TR24×5** synchronisées dans un module de levage.

La classe moteur servo BLDC/PMSM d'environ 500 W à 1 500 tr/min et l'étage 2:1 appartiennent au second cas. Le document source porte explicitement sur « TR24×5 + deux cales » ; le JSON identifie `tr24x5_wedge_lift_mujoco_v3`. Ce n'est ni une sélection commerciale ni une spécification pour les huit moteurs de traction Mecanum.

## 2. Inventaire du dépôt complet à la révision auditée

L'inventaire est calculé sur les chemins suivis dans l'index Git, donc indépendamment du sparse checkout local. À la révision inscrite dans le rapport machine, 3 269 fichiers suivis sont recensés :

| Classe | Quantité | Lecture correcte |
|---|---:|---|
| CAD neutre/fournisseur (`STEP`, `STP`, `IGES`, `SLDPRT`, etc.) | 0 | Aucun modèle CAO fournisseur/neutre trouvé dans les chemins suivis. |
| PDF | 1 | Uniquement `assets/references/underbody_photos/nhtsa_2021_elantra_sel_fuel_system_test_report.pdf`, rapport NHTSA sans lien avec la transmission Mecanum. |
| Tableur fournisseur (`XLS`, `XLSX`) | 0 | Aucun tableur fournisseur suivi. |
| Scènes Blender | 150 | Scènes de projet et de géométrie d'étude, pas des plans fabricant par défaut. |
| Exports maillés (`STL`, `OBJ`) | 34 | Maillages dérivés du projet ; ils ne deviennent pas des sources physiques par leur présence. |

Ce résultat est plus complet que le scan des fichiers visibles de la PR #63 : il compte les chemins suivis dans l'index, y compris les entrées `skip-worktree`. Il ne couvre toujours pas des plans externes au dépôt, les archives fournisseur, les fichiers non suivis ou des documents conservés hors du dépôt.

## 3. Dataset Mecanum de cycle moteur

Le fichier `mecanum_motor_duty_v1.csv` contient **1 152 lignes**, soit exactement :

- 6 cas logiciels : mission nominale, perte de verrouillage, perte de lien arrière, hauteur obsolète, rejet de commande traction arrière et arrêt d'urgence ;
- 8 rapports paramétriques : 6:1, 8:1, 10:1, 12:1, 15:1, 20:1, 25:1 et 30:1 ;
- 3 rendements paramétriques : 75 %, 85 % et 92 % ;
- 8 canaux de roues, un par roue des deux plateformes.

Chaque ligne contient notamment le couple moteur de pointe, le couple RMS, la vitesse de pointe, la puissance mécanique de pointe et l'énergie calculée. Les valeurs moteur sont obtenues par conversion idéale : vitesse moteur = vitesse roue × rapport ; couple moteur = couple roue / (rapport × rendement) ; puissance mécanique côté moteur = puissance roue / rendement. Elles ne modélisent pas les courbes réelles d'un moteur ou d'un réducteur.

### Exemple de lecture — mission nominale uniquement

Sur les 126 échantillons de la mission nominale (2,52 s), le cas paramétrique 6:1 / 75 % donne le maximum inter-roues suivant :

| Grandeur | Valeur simulée | Sens |
|---|---:|---|
| Couple moteur de pointe | 0,856659 N·m | Maximum des huit canaux roue pour ce rapport/rendement. |
| Vitesse moteur de pointe | 243,000 tr/min | Maximum des huit canaux roue pour ce rapport/rendement. |
| Puissance mécanique de pointe | 17,492 W | Conversion mécanique idéale du cycle considéré. |

Pour la même mission et le même rendement, le rapport 30:1 porte la vitesse de pointe à environ **1 215 tr/min** et réduit le couple calculé, sans réduire la puissance mécanique convertie par la même hypothèse de rendement. Ces résultats illustrent le compromis mathématique couple/vitesse ; ils ne sélectionnent ni 6:1 ni 30:1.

Les arrêts et injections de défaut ne durent que 0,16 à 0,38 s selon le cas. Ils servent à vérifier le comportement du runtime logiciel pendant ces fenêtres, pas à définir un cycle thermique représentatif ou une capacité de surcharge d'un composant réel.

## 4. Ce que le runtime valide réellement

Le rapport source est `simulation/results/hardware_runtime_closed_loop_v1.json` et son modèle est `closed_loop_deterministic_fake_hal_and_planar_mecanum_plant`. Les six scénarios passent dans ce modèle. Cela confirme les assertions du logiciel sous les conditions de simulation, pas le fonctionnement d'un matériel physique.

Les grandeurs structurantes restent conditionnelles :

| Entrée | Valeur ou état du modèle | Limite |
|---|---|---|
| Masse véhicule | 1 268,5 kg | Milieu d'une plage candidate provisoire, pas masse confirmée. |
| Part statique avant | 60 % | Hypothèse non pesée. |
| Hauteur CG | 0,55 m | Sensibilité, pas métrologie. |
| Rayon de roue effectif | 44,2 mm | Conditionnel : le rebord annulaire de flasque Ø47 dépasse le profil de roulement de 2,8 mm ; le contact sol effectif n'est pas établi. |
| Coefficients d'adhérence | longitudinal 0,55 ; latéral 0,35 | Valeurs illustratives non mesurées sur sol/rouleaux. |
| Moment de lacet | 0 N·m | Mis à zéro, faute d'inertie véhicule et de cas d'accélération angulaire validés. |
| Limiteur de couple roue | absent | Aucun plafond de couple roue n'est connecté au runtime. |
| Limites moteur/réducteur | absentes | Courbes couple-vitesse, courant, tension, thermique et ratings de réducteur non modélisés. |

Autres limites explicites du rapport source : ports capteurs/actionneurs fake-HAL déterministes, plante Mecanum plane à glissement fixe, allocation d'efforts de norme minimale sur une cinématique idéale à 45°, réaction verticale quasi-statique et non transitoire, inertie de lacet non résolue, aucun comportement régénératif, limiteur de couple, courant ou protection thermique.

Le pic de couple roue nominal déjà enregistré dans le rapport runtime est **3,854965 N·m**. Il reste un résultat de la mission synthétique et du rayon conditionnel ci-dessus ; il ne constitue pas une limite supérieure vérifiée ni une exigence fabricant approuvée.

## 5. Séparation formelle de la cible de levage TR24×5

Le document de levage donne une cible provisoire d'environ 500 W à 1 500 tr/min avec réduction 2:1 pour un moteur entraînant deux vis TR24×5. Il souligne que la cible dépend notamment d'un amortissement de charnière MJCF de 0,02 N·m·s/rad non calibré, du rendement supposé, du cycle et des pertes mécaniques. Le document précise qu'aucun moteur commercial n'est sélectionné.

Cette architecture diffère des roues Mecanum par sa charge, ses vitesses, sa cinématique, sa transmission et son modèle. **Aucune de ses valeurs (500 W, 1 500 tr/min, 2:1, 85 % ou 5 N·m en sortie) ne doit être copiée comme exigence Mecanum.** Le seul usage acceptable est de signaler un précédent de pré-dimensionnement propre à un autre sous-système.

## 6. Conditions pour dimensionner réellement la traction Mecanum

1. Établir le contact réel rouleaux-sol et le rayon effectif avec la géométrie de roue corrigée ; résoudre le dépassement de flasque.
2. Accepter des réactions de coin mesurées, les charges transitoires et l'inertie/les demandes de lacet pour des cas de mission et de défaut approuvés.
3. Définir les limites de couple roue, le freinage, l'arrêt, la régénération et le comportement en perte d'alimentation.
4. Sélectionner une topologie d'entraînement par roue et obtenir les références et fiches fabricant exactes du moteur, réducteur, frein et variateur.
5. Recalculer les profils continus, intermittents, RMS, pointe, accélération, thermique et rendement avec les inerties et courbes réelles ; vérifier chaque roue et les marges système.
6. Confirmer le chemin de couple mécanique, les paliers, les retenues et le châssis à partir des sources physiques ; corréler par des essais instrumentés.

## 7. Décision

Ce rapprochement ne choisit aucun moteur, réducteur, rapport, rendement, contrôleur ou frein Mecanum. Il n'autorise aucun achat, dimensionnement structurel final, fabrication, FEA ou fonctionnement chargé.

- `DRV-001` : `MISSING` — données fabricant et références de composants non fournies.
- `DRV-002` : `MISSING` — forces sol-roue et distribution des réactions non validées physiquement.
- `DRV-003` : `MISSING` — réactions d'arbre/palier et cas d'efforts approuvés manquants.
- `ROB-02` : `BLOCKED`.
- `MOB-01` : `BLOCKED`.

## 8. Artefacts et reproduction

- Audit : `simulation/experiments/mechanical-design/audit_compact_v2_mecanum_drive_duty_provenance_v1.py`
- Rapport : `cad/reports/robot/compact_v2_mecanum_drive_duty_provenance_v1.json`
- Validateur indépendant : `simulation/experiments/mechanical-design/validate_compact_v2_mecanum_drive_duty_provenance_v1.py`
- Validation : `cad/reports/robot/compact_v2_mecanum_drive_duty_provenance_v1_validation.json`
- Tests : `tests/test_mecanum_drive_duty_provenance_v1.py`
- Sources consolidées : `simulation/results/hardware_runtime_closed_loop_v1.json`, `simulation/results/mecanum_motor_duty_v1.csv`, `simulation/results/motor_gearbox_sizing_v1.json`, `simulation/results/motor_gearbox_design_load_sizing_v1.json`, `docs/mechanical/motor-gearbox-sizing-v1.md`.

```bash
python3 simulation/experiments/mechanical-design/audit_compact_v2_mecanum_drive_duty_provenance_v1.py
python3 simulation/experiments/mechanical-design/validate_compact_v2_mecanum_drive_duty_provenance_v1.py
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python3 -m pytest -q tests/test_mecanum_drive_duty_provenance_v1.py
```
