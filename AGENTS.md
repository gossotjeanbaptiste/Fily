# AGENTS.md

Consignes pour tout agent de code qui travaille sur Fily.

## Le projet

Fily est un convertisseur de fichiers 100 % local pour Windows : un serveur Flask sur `127.0.0.1:47815` et une interface web sombre.
Il est livré en `.msi` (PyInstaller + WiX v5). Voir `README.md` pour les formats et `PRODUCT.md` pour l'intention produit.

## Commandes

```powershell
pip install -r requirements.txt pytest
python fily.py                                         # lance Fily (ou outils/lancer_interface.bat)
python -m pytest                                       # toute la suite
python -m pytest -k donnees                            # un sous-ensemble
python installeur/recuperer_yt_dlp.py                   # yt-dlp.exe dans outils/ (requis par le build)
python -m PyInstaller installeur/Fily.spec --noconfirm # exe dans dist/
```

## Arborescence

- `src/` : packages Python.
  - `detection/` : vrai format par le contenu.
  - `formats/` : catalogue, familles, cibles.
  - `conversion/` : images, media (ffmpeg), donnees, documents.
  - `web/` : app Flask et routes.
  - `mise_a_jour/` : mise à jour automatique depuis les versions GitHub.
  - `telechargement/` : vidéo ou son depuis un lien, avec yt-dlp (programme à part, copié dans `%LOCALAPPDATA%\Fily`).
  - `fily/` : point d'entrée.
  - `version.py` : numéro de version, remplacé par le tag à la publication.
- `web/` : `templates/` et `static/` (JS découpé : outils, formats, fichiers, conversion, liens, pages, actions).
- `installeur/` : `Fily.spec`, `Fily.wxs` et `recuperer_yt_dlp.py`.
- `outils/` : `lancer_interface.bat` (lance Fily depuis le code) ; `yt-dlp.exe` y est téléchargé, non versionné.
- `tests/` : pytest, sans réseau.
- `.github/workflows/` : `tests.yml` à chaque push, `publier.yml` sur un tag `vX.Y.Z`.

## Règles de code

- Une fonction par fichier, ré-exportée dans le `__init__.py` du package. On l'appelle par l'attribut du package (`donnees.lire_csv(...)`) pour que les tests puissent la remplacer. Les aides privées commencent par `_`.
- Ne jamais faire confiance à l'extension d'un fichier : on détecte le format par son contenu, et le serveur revérifie avant de convertir.
- Textes de l'interface et messages d'erreur en français, sans tiret long (—) ni point médian (·).
- Tout reste local : aucun appel réseau, sauf la recherche de mise à jour au lancement.
- Une nouvelle bibliothèque embarquée doit être ajoutée à `requirements.txt` et à `installeur/Fily.spec` (données et imports cachés). Vérifier ensuite l'exe, pas seulement les tests.
- Toute logique nouvelle et non triviale s'accompagne d'un test dans `tests/`.

## Versions et journal

- Chaque changement notable s'ajoute à la section « Non publié » de `CHANGELOG.md`, dans le même commit.
- À la publication d'une version : renommer « Non publié » en `[X.Y.Z] - AAAA-MM-JJ`, ouvrir une nouvelle section « Non publié » vide, ajouter le lien en bas du fichier, commiter, puis pousser le tag `vX.Y.Z`.
- Ne jamais pousser un tag de version sans demande explicite du propriétaire du projet.
