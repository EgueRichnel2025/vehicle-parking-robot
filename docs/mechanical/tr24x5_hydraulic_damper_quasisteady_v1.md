# Amortisseur hydraulique : modèle quasi-stationnaire V1

Date : 20 décembre 2026. Modèle analytique simplifié de présélection, sans composant réel.

## Pourquoi séparer amortissement et verrouillage ?

Un amortisseur hydraulique dissipe l'énergie pendant le mouvement. Il ne fournit pas, à lui seul, une retenue statique fiable de la charge. La course se termine donc ici sur une butée mécanique ; la vitesse résiduelle et son énergie cinétique sont les grandeurs à reprendre par un verrou mécanique indépendant, qui n'est pas dimensionné dans cette étude.

## Modèle

La charge d'entrée est 7 063,2 N, hypothèse non vérifiée, avec masse inertielle équivalente P/g. Jeu initial : 8,25 mm ; course disponible : 20 mm. Le débit est Q = A_p × v. La perte de pression d'orifice suit Δp = ρ/2 × (Q/(Cd × A_eff))². La force hydraulique est F = A_p × Δp.

Au-dessus d'une pression de tarage supposée de 3 MPa, une loi d'ouverture progressive augmente la section de la valve de décharge. La pression est plafonnée à 15 MPa pour représenter une limite de présélection. Les surfaces de piston (300/500/700 mm²) et diamètres d'orifice (0,6/0,8/1,0 mm) sont balayés, soit 9 cas. La densité, le coefficient de décharge et la loi de valve sont des hypothèses, pas des caractéristiques d'un produit.

## Résultats produits

Le script exporte, pour chaque cas, la pression et la force maximales, la vitesse résiduelle à la butée, l'énergie dissipée par l'huile et l'énergie cinétique restant à reprendre mécaniquement. Un contrôle de sensibilité compare les pas d'intégration de 10 et 5 µs.

## Limites

Le modèle est quasi-stationnaire et incompressible : il ne résout pas la dynamique de pression, la compressibilité, la cavitation, l'aération, l'échauffement, les fuites, les joints, l'inertie de valve ni les transitoires réels. Les paramètres hydrauliques sont illustratifs. L'impact sur la butée et le verrou mécanique ne sont pas modélisés ni dimensionnés.

La charge n'est pas vérifiée par une donnée OEM. Aucun amortisseur n'est sélectionné, aucun verrou n'est dimensionné, aucune architecture n'est validée et aucun levage de véhicule n'est autorisé sur cette base.
