# CV Tailor — adaptation automatique de CV par offre

Outil en **Python** qui adapte mon CV (HTML) au texte d'une offre d'emploi : il repère les mots-clés de l'offre qui correspondent à mes compétences, les met en valeur dans le CV, calcule un score de correspondance, puis exporte le résultat en PDF.

Utilisé pour une soixantaine de candidatures ciblées lors de ma recherche d'alternance/stage — sans jamais se connecter automatiquement à un site de recrutement, l'envoi reste manuel.

## Fonctionnement

1. Lit le texte d'une offre (fichier `.txt`)
2. Normalise le texte et recherche une liste de mots-clés dérivés du CV (langages, outils, réseau…)
3. Met en surbrillance les compétences qui matchent dans le CV HTML
4. Calcule un score de correspondance
5. Exporte le CV adapté en PDF via WeasyPrint

## Utilisation

```bash
pip install -r requirements.txt
# macOS : WeasyPrint peut nécessiter `brew install pango gdk-pixbuf libffi`

python3 tailor_cv.py --offer exemple_offre.txt --out cv_adapte.pdf
```

## Fichiers

- `tailor_cv.py` — script principal
- `CV-Yanis-Hamoudi.html` — CV source (structure HTML utilisée comme gabarit)
- `exemple_offre.txt` — exemple d'offre pour tester le script

## Stack

Python, BeautifulSoup (parsing HTML), WeasyPrint (export PDF), expressions régulières.
