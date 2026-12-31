# Compact V2 Mecanum — état de préparation des sources physiques V1

**Date :** 31 décembre 2026  
**Statut :** `PHYSICAL_SOURCE_READINESS_NOT_MET`  
**Décision :** aucune source physique suffisante n'est actuellement acceptée dans les onze lignes d'entrée exigées. `ROB-02` et `MOB-01` restent `BLOCKED`.

## 1. Objet et règle d'autorité

Les PR #61 et #62 ont terminé la cartographie des références historiques et la consolidation des interfaces d'étude. L'étape suivante dépend désormais de sources contrôlées : plans/CAD du motoréducteur, arbre de sortie réel, section et matériau du châssis robot, mesures de charges et spécifications des composants.

Ce contrôle relie le registre mécanique existant `docs/mechanical/registers/mechanical-input-evidence-register-v1.csv` à l'inventaire du système de fichiers visible. Il n'infère jamais une dimension réelle à partir d'un nom de fichier, d'une scène Blender, d'un export facettisé ou d'une enveloppe de catalogue.

## 2. Résultat d'inventaire — portée limitée à l'extraction visible

Le dépôt local est en **sparse checkout**. Le rapport machine consigne la couverture Git au moment du scan : nombre total de fichiers suivis, nombre de fichiers `skip-worktree`, nombre de fichiers suivis visibles et fraction visible. Les nombres ci-dessous décrivent donc l'espace de travail présent, et non l'intégralité du dépôt GitHub ni un éventuel dossier fournisseur externe.

| Classe de fichiers dans l'espace visible | Nombre | Interprétation |
|---|---:|---|
| CAD fournisseur/neutre (`STEP`, `STP`, `IGES`, `SLDPRT`, etc.) | 0 | Aucun modèle fournisseur exploitable trouvé dans les chemins visibles. |
| Plans et fiches PDF | 0 | Aucun plan technique ou datasheet PDF trouvé dans les chemins visibles. |
| Tableurs fournisseur (`XLSX`, `XLS`) | 0 | Aucun tableur fournisseur trouvé dans les chemins visibles. |
| Exports maillés (`STL`, `OBJ`) | 11 | Maillages dérivés du projet ; aucune provenance OEM ou métrologie n'est déduite. |
| Scènes Blender (`BLEND`) | 137 | Scènes d'étude/présentation ; leur présence ne les rend pas autoritatives. |

**Limite importante :** l'absence d'un fichier dans cette extraction partielle ne prouve pas son absence du dépôt distant complet, d'un autre dossier du PC, d'un fournisseur ou d'une archive partagée. Ce scan ne justifie donc aucune déclaration « aucun plan n'existe ». Il établit seulement ce qui est visible et inventoré dans cette extraction.

## 3. Entrées du registre mécanique toujours `MISSING`

Le rapport a repris les critères et autorités attendues du registre d'entrée existant. Les onze identifiants suivants ne portent aucune observation acceptée, référence de source, empreinte de fichier ou revue renseignée :

| ID | Preuve requise | Autorité attendue | Impact |
|---|---|---|---|
| `CFG-003` | Famille de roues/entraînement choisie et interfaces contrôlées | Revue d'architecture mécanique | Bloque ROB-02 et la base de charges roues. |
| `MET-001` | Identité/révision réelle du longeron ou membre robot | Châssis réel ou plan contrôlé | Bloque la conception de l'interface. |
| `MET-002` | Relevé d'interface châssis complet (17 champs) | Relevé physique ou plan contrôlé | Bloque la définition d'assemblage. |
| `MET-003` | Section et épaisseurs de paroi aux points d'attache | Mesure ou plan de fabrication contrôlé | Bloque découpes, renforts et liaisons. |
| `MET-004` | Nuance, état et traçabilité matière | Certificat fournisseur/fabricant ou identification vérifiée | Bloque calcul structurel et fabrication. |
| `LOAD-002` | Réactions essieu/roue/coin avant et arrière | Pesée calibrée dans un état défini | Bloque les supports roues et le partage de charge. |
| `LOAD-004` | Cas de charge opérationnels combinés et combinaisons | Autorité de conception/sécurité mécanique | Bloque ROB-02, MOB-01 et P1. |
| `DRV-001` | Moteur, réducteur, frein et contrôleur | Fiches fabricant et références exactes | Bloque choix et dimensionnement de l'entraînement. |
| `DRV-002` | Efforts sol-roue et distribution des réactions | Modèle approuvé et essais instrumentés requis | Bloque MOB-01. |
| `DRV-003` | Réactions de paliers, torsion/flexion et défauts de l'arbre | Données drivetrain sélectionnées et cas de charge approuvés | Bloque l'analyse structurelle de ROB-02. |
| `JNT-001` | Définition complète de liaison longeron-renfort/support | Géométrie et matériau vérifiés | Bloque G2 et toute libération de fabrication. |

Le résultat est **0 élément accepté sur 11**. Ce n'est pas une valeur de complétude des composants du véhicule : c'est le nombre de justificatifs contrôlés acceptés pour les entrées listées.

## 4. Ordre de collecte qui déverrouille réellement le travail

1. `CFG-003` : approuver le choix de famille de locomotion et les interfaces cibles.
2. `DRV-001` : fournir le fabricant, les références exactes et les fiches du moteur/réducteur/frein/contrôleur, dont couples continu, pointe, blocage, vitesses, rapport, cycle et limites thermiques.
3. `MET-001/002/003` : identifier le châssis robot construit ; fournir un plan contrôlé ou les 17 mesures, avec photos, repères, instrument, calibration et incertitudes ; relever le profil et les épaisseurs réels du longeron.
4. `MET-004` : tracer les matériaux et leur état.
5. `LOAD-002/004` : mesurer les réactions aux roues et approuver les cas opérationnels, impact, freinage, blocage et défaut.
6. `DRV-002/003` : valider les efforts de contact et les réactions d'arbres/paliers à partir de composants choisis et de cas de charge approuvés.
7. `JNT-001` : détailler l'attache du support au longeron réel, puis seulement relancer la conception structurelle.

Les plans de la Hyundai Elantra peuvent aider à identifier le véhicule porteur, mais ne donnent pas à eux seuls la section réelle du châssis du robot, ses soudures, ses modifications, ni les références du motoréducteur Mecanum.

## 5. Artefacts reproductibles

- Registre source existant : `docs/mechanical/registers/mechanical-input-evidence-register-v1.csv`
- Audit : `simulation/experiments/mechanical-design/audit_compact_v2_mecanum_physical_source_readiness_v1.py`
- Rapport : `cad/reports/robot/compact_v2_mecanum_physical_source_readiness_v1.json`
- Validateur indépendant : `simulation/experiments/mechanical-design/validate_compact_v2_mecanum_physical_source_readiness_v1.py`
- Résultat de validation : `cad/reports/robot/compact_v2_mecanum_physical_source_readiness_v1_validation.json`
- Tests : `tests/test_mecanum_physical_source_readiness_v1.py`

Commandes :

```bash
python3 simulation/experiments/mechanical-design/audit_compact_v2_mecanum_physical_source_readiness_v1.py
python3 simulation/experiments/mechanical-design/validate_compact_v2_mecanum_physical_source_readiness_v1.py
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python3 -m pytest -q tests/test_mecanum_physical_source_readiness_v1.py
```

Le validateur recalculera les classes de fichiers visibles et l'empreinte du registre d'entrée. Comme le dépôt est en sparse checkout, les nombres de couverture de l'instantané peuvent changer à mesure que la sélection des chemins et les commits évoluent ; la limite de portée doit rester explicite.

## 6. Décision

Aucune cote, nuance de matériau, charge, référence de motoréducteur, roulement, ajustement ou interface physique n'est créée par cette revue. Les 137 scènes Blender et les 11 exports maillés ne remplacent pas les sources manquantes. Les prochains calculs mécaniques ne doivent pas être promus au rang de validation physique avant l'acceptation des preuves sources correspondantes.

- `ROB-02` : `BLOCKED`
- `MOB-01` : `BLOCKED`
- Autorité physique : non établie.
- Dimensionnement structurel, fabrication et fonctionnement chargé : non autorisés.
