<!-- SPDX-License-Identifier: CC-BY-4.0 -->
# TR24×5 — comparaison des architectures de pied et d'ancrage

**Date :** 23 décembre 2026  
**Statut :** `CONCEPT_TOPOLOGY_COMPARISON_NO_SELECTION_NO_ANCHOR_DESIGN`  
**Périmètre :** comparaison qualitative des chemins d'effort et de l'intégration des interfaces pied–dalle.

## 1. Entrées disponibles

Le relevé atelier/dalle reste `UNSURVEYED` : aucun des 16 champs relatifs à la dalle n'est renseigné. L'écran géométrique précédent donne seulement des fenêtres latérales brutes de 55, 50 et 40 mm pour les profils SHS 50×50×4, 60×60×4 et 80×80×5. Ces valeurs précèdent les jeux, les enveloppes d'installation, les rondelles et les distances d'arête. Les anciens repères centraux sont exclus car ils traversent les enveloppes des profilés.

Les réactions de quatre appuis calculées dans le modèle global sont des réactions de points idéalisés pour des cas de charge limités ; elles ne constituent pas encore les efforts simultanés de dimensionnement d'un groupe d'ancrages ni les pressions de contact d'un pied réel.

## 2. Architectures étudiées

### A — Oreilles latérales extérieures

Des oreilles ou ailes seraient ajoutées à l'extérieur des longerons et de la traverse, avec une liaison dimensionnée vers la grille. Atout : déplacer les zones de fixation hors des parois des profilés et améliorer l'accès. Risques principaux : porte-à-faux, prying, flexion locale et concentration des efforts dans les soudures/boulons. La fenêtre libre actuelle de 40–55 mm peut être insuffisante ; un élargissement de l'empreinte pourrait être nécessaire.

### B — Platine continue sous la grille

Une platine continue ou segmentée reprendrait les membres de base et reporterait les efforts vers des ancrages périphériques. Atout : base commune et possibilité de répartir les réactions. Risques : flexion locale, contact imparfait sur dalle non plane, partage non uniforme, prying, masse et retrait de soudage. La platine de 160×650 mm héritée n'est qu'une empreinte visuelle et ne doit pas être interprétée comme une épaisseur ou une pièce validée.

### C — Appuis indépendants

Des sabots distincts seraient placés dans des zones dégagées et reliés aux membres de la grille par des interfaces dédiées. Atout : dissocier l'accès aux fixations de l'encombrement des profilés et adapter les appuis localement. Risques : redistribution hyperstatique, perte de contact, sensibilité au niveau de dalle et multiplication des interfaces à inspecter.

## 3. Comparaison sans classement artificiel

Aucune pondération n'est attribuée : les données nécessaires à une notation crédible manquent. Les trois architectures restent géométriquement plausibles comme familles de concepts, mais aucune n'est dimensionnée ni sélectionnée. Le choix devra tenir compte des réactions simultanées par appui, de la dalle réelle, du produit d'ancrage, de l'accès de pose, des procédés atelier et de la maintenabilité.

## 4. Données bloquantes

- Relevé de plan, épaisseur, niveau, rives, ouvertures, joints et fissures de la dalle.
- Résistance du béton, détection des armatures et des réseaux incorporés.
- Enveloppes simultanées de force et de moment aux quatre appuis.
- Produit d'ancrage approuvé, diamètre, profondeur, entraxes, distances aux bords et enveloppe de pose.
- Sections, épaisseurs, tolérances et détails réels des membres de base.
- Capacité atelier, qualifications de soudage, inspection et métrologie.
- Revue structurelle indépendante et autorisation du propriétaire du site.

## 5. Décision

**Aucune architecture retenue.** La prochaine porte est le relevé réel de la dalle et de l'atelier, puis l'extraction d'une enveloppe de réactions simultanées par appui. Après cela seulement, une ou plusieurs interfaces cotées pourront être développées et soumises à une revue indépendante.

Aucun diamètre de trou, axe d'ancrage, épaisseur de platine ou dimension d'oreille/sabot n'est proposé. Aucun perçage, achat, fabrication ou chargement n'est autorisé par cette comparaison.

## 6. Reproduction

- Générateur : `simulation/experiments/mechanical-design/compare_tr24x5_foot_anchor_architectures_v1.py`
- Résultats : `simulation/results/tr24x5_foot_anchor_architecture_comparison_v1/`
- Tests : `tests/test_tr24x5_foot_anchor_architecture_comparison_v1.py`
