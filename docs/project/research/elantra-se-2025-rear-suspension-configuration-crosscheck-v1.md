# Elantra SE 2025 — recoupement de la configuration de suspension arrière V1

**Date :** 1 janvier 2027  
**Statut :** REAR_SUSPENSION_ARCHITECTURE_CONFIRMED_FOR_PUBLISHED_US_SE_TRIM_PART_NUMBER_STILL_VIN_UNVERIFIED  
**Cible :** rear_torsion_beam dans le registre d'inspection du soubassement.

## 1. Résultat

La spécification de comparaison officielle de Hyundai USA confirme que l'Elantra SE 2025 du marché américain est publiée avec un essieu arrière à poutre de torsion couplée (coupled torsion beam axle). La même table réserve la suspension arrière multibras à la finition N Line : elle est indiquée comme indisponible pour les quatre premières finitions, dont SE.

La page officielle permet également de recouper la configuration générale du véhicule SE : moteur quatre cylindres en ligne de 2,0 L, injection multipoint (MPI), transmission IVT Ces caractéristiques correspondent à la configuration de référence examinée, mais ne remplacent pas l'identification VIN/build d'un véhicule particulier.

## 2. Sources

### 2.1 Spécification officielle Hyundai USA

[2025 Hyundai Elantra SE — Hyundai USA](https://www.hyundaiusa.com/us/en/vehicles/2025-elantra/se)

La page présente une comparaison de cinq colonnes dans l'ordre SE, SEL Sport, SEL Convenience, Limited, N Line. Dans la première colonne, le moteur est un quatre cylindres de 2,0 L, le système d'alimentation est MPI et la transmission est l'IVT. Dans la ligne de suspension arrière, Coupled torsion beam axle est standard sur les quatre premières colonnes ; Multi-link rear suspension est indisponible sur ces quatre finitions et standard sur N Line.

Cette source constructeur permet donc de fermer l'ambiguïté de famille cinématique pour la finition SE publiée : il s'agit bien d'une architecture à essieu de torsion couplé, et non d'un multibras.

### 2.2 Catalogue secondaire filtré sur Elantra SE 2025 2.0L

[OEM Parts Online — Suspension, Springs & Related Components, route filtrée SE 2.0L](https://hyundai.oempartsonline.com/v-2025-hyundai-elantra--se--2-0l-l4-gas/suspension--suspension-springs-and-related-components) et [OEM Hyundai Parts — diagramme Axle Beam 5, route SE 2.0L](https://www.oemhyundaiparts.com/v-2025-hyundai-elantra--se--2-0l-l4-gas/suspension--suspension-springs-and-related-components?assembly=5)

Les routes catalogue filtrées sur 2025 Hyundai Elantra SE 2.0L L4 Gas présentent l'assemblage Axle Beam ; la liste de pièces du diagramme 5 donne 55101-AAHY0 comme Axle Beam, avec la description « Elantra. Torsion axle, from 08/07/2023. » Cette entrée est cohérente avec la spécification constructeur du type de suspension SE.

La fiche détaillée [HyundaiPartsDeal — 55101-AAHY0 Torsion Axle Beam](https://www.hyundaipartsdeal.com/genuine/hyundai-torsion-axle-complete~55101-aahy0.html) nomme la pièce Torsion Axle Complete, indique une application Elantra 2024–2026 avec moteurs DOHC-MPI ou DOHC-TCI/GDI, mais demande de sélectionner le véhicule pour confirmer le fitment exact.

Le recoupement améliore la confiance dans 55101-AAHY0 comme candidat de poutre de torsion pour cette configuration. Il ne constitue pas une validation d'applicabilité par VIN, usine, date de production, supersession ou numéro de série.

## 3. Classification dans le registre

Le générateur ajoute deux vehicle_configuration_references à la cible rear_torsion_beam :

- la spécification officielle Hyundai USA pour l'architecture SE ;
- le catalogue secondaire filtré SE 2.0L listant 55101-AAHY0.

Le recoupement de deux catalogues de distributeurs distincts reste une preuve de catalogue secondaire, pas une pièce physiquement identifiée sur un véhicule. La référence de service CN7 existante reste signalée comme source de portée limitée ; elle n'est pas transformée en documentation Hyundai TechInfo authentifiée.

## 4. Limites qui restent inchangées

- rear_torsion_beam reste NOT_INSPECTED : aucune inspection physique n'a été effectuée.
- geometry_authority=NONE : aucun centre de poutre, section, contour, point de fixation, coordonnée, dimension ou enveloppe n'est dérivé de ces pages.
- Le VIN, l'usine, la date de production et l'état réel du véhicule candidat ne sont pas confirmés.
- La spécification de suspension ne prouve pas la matière, l'épaisseur, la résistance, les charges, les propriétés de fatigue, les jeux, ni le comportement en débattement.
- La galerie Copart reste une annonce non revue visuellement pour cette cible ; aucune photo d'installation n'est acceptée.
- La route catalogue secondaire ne remplace pas un EPC Hyundai authentifié filtré par VIN.

Aucune autorité de support, de contact, de levage ou de dégagement robot n'est ajoutée.

## 5. Décision projet

La famille d'architecture arrière est désormais confirmée pour la configuration publiée 2025 Elantra SE US. L'identité de la pièce montée, sa géométrie as-built, ses caractéristiques de matière et la cinématique en charge restent à vérifier.

VEH-02 reste PARTIAL ; VEH-001 et VEH-002 restent MISSING ; VEH-04, ROB-02 et MOB-01 restent BLOCKED. Les 25 cibles demeurent NOT_INSPECTED, sans mesures physiques nouvelles.
