# Child Memories — fichiers d'impression

| Fichier | Taille réelle | Quantité (photo) |
|---|---|---|
| 1_banniere_centrale | 9 m × 2 m — PDF à l'échelle **1:2** (4,5 m × 1 m) | 1 |
| 2_banniere_verticale | 2 m × 6 m — PDF à l'échelle **1:2** (1 m × 3 m) | 2 |
| 3_affiche_chevalet | 1 m × 1,5 m — PDF 1:1 | 2 |
| 4_drapeau_lampadaire | 0,8 m × 2 m — PDF 1:1 | selon lampadaires |
| 5/6/7 panneaux | 60 × 40 cm — PDF 1:1 | 1 chacun |

Textes, logo et fonds sont **vectoriels**. L'illustration « Child Memories » (personnages) vient de l'affiche
de l'association, agrandie ×4 par IA (EDSR) : nette à distance de lecture normale. Pour une qualité maximale,
déposer le fichier original HD de l'affiche dans `assets/child_memories_poster_hd.jpg` et relancer.
Pas de fond perdu inclus : le contenu important est à ≥ 10 cm des bords (œillets / ourlets).

Relancer : `python3 banners/prep_art.py && python3 banners/build_banners.py && node banners/render.js`
(site web : `CONFIG` en haut de `build_banners.py`).
