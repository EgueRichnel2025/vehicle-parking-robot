# TR24x5 V3 — audit des pieds et fixations visuelles

## Conclusion

Le code source des pieds de paliers confirme que les pieds et leurs « boulons » sont des éléments de représentation, pas des assemblages boulonnés définis.

Le générateur de pied utilise un cube plein auquel il assigne les dimensions de l'enveloppe, puis ajoute un modificateur BEVEL. Les fonctions de construction des pieds ne réalisent aucune soustraction pour créer des perçages.

Les éléments appelés « foot bolt » sont des cylindres séparés, de rayon 3 mm, de longueur 6 mm et de 24 sommets. Deux cylindres sont positionnés à ±28 mm du centre suivant la longueur du pied. Ils se superposent visuellement au bloc plein ; aucun trou, filetage, écrou, rondelle ou serrage n'est généré.

## Implication

Les dimensions 6 × 6 × 6 mm mesurées sur le GLB correspondent aux cylindres graphiques. Elles ne permettent pas de conclure qu'il faut utiliser des vis M6. De même, les marges visuelles au bord du pied ne sont pas des distances au bord d'un trou.

## À concevoir avant l'analyse locale de la plaque

Il faut définir, pour chaque pied, une des solutions de liaison réelles (boulonnage ou soudage), puis documenter :
- la géométrie et les coordonnées des trous, ou la préparation de soudure ;
- la spécification des vis/écrous/rondelles, la classe, l'engagement et la précharge, ou le détail de soudure ;
- le matériau du pied et de la plaque, les tolérances et l'accès au montage ;
- les torseurs simultanés à six composantes au plan de fixation pour chaque cas gouvernant.

Aucune fixation ne doit être dimensionnée à partir du cylindre graphique de 6 mm. Le FEA local reste bloqué tant que les attaches réelles, le matériau et les efforts ne sont pas connus.
