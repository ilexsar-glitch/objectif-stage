# Objectif Stage

Annuaire des structures susceptibles d'accueillir des jeunes en stage, proposé par le Point Information Jeunesse de Saint-André-lez-Lille. Consultation sur tablette, fonctionne hors ligne une fois chargé.

- `site/` : ce qui est publié sur GitHub Pages (ne pas modifier à la main, il est généré). La publication se fait toute seule à chaque modification de `main` (`.github/workflows/pages.yml`).
- `source/template.html` : l'interface.
- `data/base-structures.json` : la base de référence, avec pour chaque fiche sa source et son statut de vérification (notes internes, non publiées).
- `source/build.py` : régénère `site/` à partir de la source et de la base.

Les informations publiées sont des coordonnées professionnelles déjà publiques. Une structure peut demander la modification ou le retrait de sa fiche auprès du Point Information Jeunesse.
