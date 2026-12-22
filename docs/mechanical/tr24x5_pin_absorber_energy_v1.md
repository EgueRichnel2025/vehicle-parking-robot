# Broche de retenue + absorbeur d'énergie — bilan exploratoire V1

Date : 20 décembre 2026. Cette étude est un bilan énergétique de premier ordre, pas une simulation dynamique ni un dimensionnement.

## Principe

Une broche de capture retient le chariot après une chute initiale, tandis qu'un absorbeur doté d'une course finie transforme l'énergie en chaleur ou autre dissipation contrôlée. La broche seule crée un arrêt brutal ; le ressort seul restitue l'énergie et peut provoquer un rebond. Un élément dissipatif est donc indispensable dans le concept hybride.

## Hypothèses et méthode

- Charge hypothétique par roue : 7 063,2 N, issue d'un cas véhicule de 1 600 kg avec répartition 60 % avant et facteur dynamique 1,5. Cette base n'est pas vérifiée par VIN, GVWR ou GAWR.
- Pic MuJoCo de 34 234,805 N : conservé séparément comme contexte de simulation antérieure, non mesuré et non admissible comme charge nominale.
- Chute initiale balayée : 6,25 / 8,25 / 12,25 / 20,5 mm.
- Course absorbeur balayée : 2 / 5 / 10 / 15 / 20 / 25 / 30 mm.
- Énergie à gérer : E = P × (chute + course absorbeur), en tenant compte du travail de la charge pendant la course d'arrêt.
- Force moyenne idéale d'un absorbeur à force constante : Fmoy = E / course.
- Pic d'un ressort linéaire idéal depuis zéro : Fpic = 2E / course. Ce ressort stocke l'énergie et ne la dissipe pas ; son rebond est possible. Ce chiffre ne décrit pas un amortisseur réel.

## Exemple

Pour une chute de 8,25 mm et une course dissipative de 10 mm, sous la charge hypothétique de 7 063,2 N :

- énergie à gérer : 128,9 J ;
- force moyenne idéale à force constante : 12,89 kN ;
- pic équivalent d'un ressort linéaire idéal : 25,78 kN ;
- le ressort seul n'est pas une solution de sécurité : il doit être associé à une dissipation et à une retenue indépendante contre le rebond.

Les chiffres changent radicalement si l'on emploie le pic MuJoCo de 34,235 kN comme force d'entrée ; ce pic est ici isolé dans les résultats et n'est pas traité comme une charge de conception.

## Résultat du balayage

Le script produit 56 configurations pour chacun des deux contextes de charge, soit 112 cas. CSV et JSON : `simulation/results/tr24x5_pin_absorber_energy_v1/`.

Le balayage montre le compromis : une course plus grande réduit la force moyenne requise pour absorber la même énergie, mais exige plus de volume et de contrôle de déplacement. L'absorbeur doit être choisi avec une courbe force-course réelle, un taux de dissipation, un arrêt de fin de course et une retenue anti-rebond indépendants.

## Limites

- bilan énergétique sans résolution temporelle ; aucun pic de contact calculé ;
- charge de roue non vérifiée ;
- aucune répartition entre deux côtés créditée ;
- aucun amortisseur, ressort, matériau, course utile ou composant choisi ;
- pas de fatigue, température, vieillissement, tolérances, FEA, test de preuve ou essai physique ;
- aucune validation structurelle et aucun levage réel autorisé.

## Livrables

- Script : `simulation/experiments/mechanical-design/screen_tr24x5_pin_absorber_energy_v1.py`
- Résultats : `simulation/results/tr24x5_pin_absorber_energy_v1/`
