# Compact V2 — budget combiné d'alignement angulaire et de centrage clé AF4 / empreinte M6

**Date :** 28 décembre 2026  
**Statut :** `PARAMETRIC_COMBINED_ANGULAR_TRANSLATION_BUDGET_COMPLETE`  
**Décision :** à partir du profil de clé polygonal worst-case et de l'empreinte M6 minimale, une borne conservative du décalage radial de centrage a été calculée en fonction de l'erreur angulaire. Le jeu disponible est de 10 µm par face à alignement idéal, tombe à 0,80 µm à 0,50° et le profil centré interfère à 0,75°. Cette sensibilité ne définit pas une tolérance d'assemblage.

## 1. Entrées et géométrie de référence

| Paramètre | Valeur worst-case |
|---|---:|
| Clé ISO 2936 AF4 — largeur sur plats maximale | 4,000 mm |
| Clé ISO 2936 AF4 — sur-coins maximal | 4,530 mm |
| Empreinte ISO 7380-1 M6 — largeur sur plats minimale | 4,020 mm |
| Apothème interne minimum | 2,010 mm |
| Apothème de la clé polygonale proxy | 2,000 mm |
| Jeu centré à 0° | 0,010 mm par face |

Le profil mâle est celui du pré-écran à 12 sommets construit comme l'intersection d'un cercle de rayon 2,265 mm avec les six demi-plans d'apothème 2,000 mm. L'empreinte femelle est approchée par six faces planes dont l'apothème vaut 2,010 mm.

## 2. Méthode de budget combiné

Pour un angle de rotation relatif `δ`, le support de la clé est évalué sur les six normales de l'empreinte. Chaque face conserve une marge `c_j = a_socket − h_j(δ)`.

Une borne radiale suffisante pour toute direction de décalage du centre est :

`|d| ≤ min_j(c_j)`.

En effet, pour tout vecteur `d`, sa projection sur chaque normale est inférieure ou égale à `|d|`. Cette borne circulaire est conservatrice : la région complète des translations possibles est un polygone à six faces, potentiellement plus large dans certaines directions. Les valeurs sont nulles dès qu'une face est déjà en interférence à centrage parfait.

Le balayage reprend les 81 angles de 0 à 2° par pas de 0,025° du rapport de section clé/empreinte, sans nouveau modèle physique.

## 3. Résultats

| Désalignement angulaire relatif | Jeu minimal restant par face | Décalage radial garanti, toute direction | Lecture |
|---:|---:|---:|---|
| 0° | 0,01000 mm | 0,01000 mm | passe, centré ou décalé dans la borne |
| 0,10° | 0,00815 mm | 0,00815 mm | marge très faible |
| 0,25° | 0,00538 mm | 0,00538 mm | marge réduite |
| 0,50° | 0,00080 mm | 0,00080 mm | marge presque épuisée |
| 0,5438° | ≈ 0 mm | ≈ 0 mm | contact du modèle |
| 0,75° | −0,00374 mm | 0 mm | interférence même centré |
| 1,00° | −0,00825 mm | 0 mm | interférence même centré |

La limite angulaire calculée à centrage parfait reste `0,5438027°`, en concordance avec le rapport `compact_v2_mecanum_iso2936_key_hex_socket_alignment_v1.json`.

## 4. Conséquence sur l'assemblage

L'erreur angulaire et le décalage du centre ne doivent pas être traités comme deux tolérances indépendantes. Au fur et à mesure que la clé se désaligne, la marge de translation diminue presque jusqu'à zéro ; à la limite de contact, le budget de centrage garanti disparaît. Les chanfreins d'entrée peuvent faciliter l'auto-alignement en pratique, mais ils ne sont pas dimensionnés dans ce modèle.

Le résultat ne prescrit ni gabarit ni tolérance d'orientation de 0,54° : il révèle seulement que la combinaison AF maximal mâle / AF minimal femelle est très sensible dans cette section construite. Il faut un dessin fournisseur des coins de clé et de l'entrée de douille, une chaîne de tolérances réelle et un essai d'insertion pour choisir un budget d'assemblage.

## 5. Limites et décision

- La section mâle à 12 sommets et la section femelle régulière sont des profils analytiques proxy, non des CAO fournisseur.
- Les rayons de coins, chanfreins, bavures, revêtements, contamination, usure, défauts d'axe et élasticité sont absents.
- La borne de translation est une borne circulaire suffisante, pas le domaine hexagonal exact.
- Le calcul ne couvre pas l'outil L complet, l'accès de la main, le swing, le couple de serrage, le filetage, la précharge ou la tenue structurelle.

**Décision :** budget combiné de géométrie screené uniquement. Aucune compatibilité produit, tolérance d'assemblage, clé ou vis n'est acceptée ; aucune libération fabrication, structurelle ou opération chargée. `ROB-02` reste `BLOCKED`.

## 6. Reproduction

```bash
python3 simulation/experiments/mechanical-design/audit_compact_v2_mecanum_iso2936_key_socket_combined_alignment_budget_v1.py
python3 -m pytest -q tests/test_mecanum_iso2936_key_socket_combined_alignment_budget_v1.py
```

Artefacts :
- Audit : `simulation/experiments/mechanical-design/audit_compact_v2_mecanum_iso2936_key_socket_combined_alignment_budget_v1.py`
- Rapport : `simulation/results/compact_v2_mecanum_iso2936_key_socket_combined_alignment_budget_v1.json`
- Balayage CSV : `simulation/results/compact_v2_mecanum_iso2936_key_socket_combined_alignment_budget_v1.csv`
- Test : `tests/test_mecanum_iso2936_key_socket_combined_alignment_budget_v1.py`

## 7. Références normatives

- ISO 2936:2014, Tableau 1 — dimensions de clé AF4.
- ISO 7380-1:2022, Tableau 1 — dimension de l'empreinte hexagonale M6.
