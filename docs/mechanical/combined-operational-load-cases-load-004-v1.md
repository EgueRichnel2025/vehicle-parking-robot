# LOAD-004 — registre des cas de charge opérationnels combinés

## Objet

Définir la structure de collecte et de revue des cas de charge gouvernants avant tout dimensionnement mécanique. Le registre couvre sept familles : charge verticale statique, accélération/freinage longitudinal, virage latéral, répartition asymétrique entre roues, arrêt d'urgence, sol irrégulier/élévation d'une roue, et états de défaut ou de transport pertinents.

## Données à établir

Pour chaque cas, renseigner la configuration exacte du véhicule, l'état de charge utile, la description du scénario, les composantes d'effort/moment avec unités, les paramètres dynamiques applicables, les hypothèses, incertitudes, références de preuve et disposition de revue. Documenter séparément les combinaisons, la simultanéité justifiée, les facteurs et leur base, le spectre de répétition/fatigue et la méthode de sélection des cas gouvernants.

## Autorité et limites

Les accélérations, décélérations, coefficients de frottement, impacts, facteurs de charge, facteurs de sécurité et combinaisons ne sont pas préremplis : ils doivent provenir d'exigences vérifiées, de mesures représentatives ou de normes applicables, puis être explicitement acceptés par l'autorité mécanique/sécurité responsable. Ne pas reprendre des valeurs illustratives de simulation comme charges de conception. Ne pas supposer un partage égal entre roues ni la simultanéité de cas sans justification.

Le validateur contrôle la présence et la cohérence structurelle des champs ; même un dossier complet reste `COMPLETE_PENDING_INDEPENDENT_ENGINEERING_REVIEW`. Il n'accorde aucune approbation de charge, autorisation de dimensionnement, FEA, fabrication ou exploitation physique.

## État initial

Le modèle JSON est volontairement vide (`TEMPLATE_EMPTY`). `LOAD-004` reste `MISSING` dans le registre d'évidence jusqu'à production et acceptation des preuves réelles. `LOAD-002` (pesée quatre coins) reste une entrée indépendante ; ses résultats pourront alimenter le cas vertical, sans suffire à approuver les combinaisons.
