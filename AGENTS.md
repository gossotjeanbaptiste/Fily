# AGENTS.md

Consignes pour tout agent de code qui travaille sur Fily.

## Le projet

Fily est un convertisseur de fichiers 100 % local pour Windows : un serveur Flask sur `127.0.0.1:47815` et une interface web sombre.
Il est livré en `.msi` (PyInstaller + WiX v5). Voir `README.md` pour les formats et `PRODUCT.md` pour l'intention produit.

## Commandes

```powershell
pip install -r requirements.txt pytest pytest-xdist
python fily.py                                         # lance Fily (ou outils/lancer_interface.bat)
python -m pytest                                       # toute la suite, ou `-n 4` en plus pour quatre tests à la fois (pytest-xdist)
python -m pytest -k donnees                            # un sous-ensemble
python -m pytest -m reseau                             # vraies photos RAW, téléchargées puis effacées (20 Mo)
python installeur/recuperer_yt_dlp.py                   # yt-dlp.exe dans outils/ (requis par le build)
python installeur/recuperer_whisper.py                  # whisper.cpp dans outils/whisper/ (requis par le build)
dotnet publish outils-unreal -c Release -o build/fily-unreal  # fily-unreal.exe (assets Unreal, .NET 10 ; requis par le build)
python -m PyInstaller installeur/Fily.spec --noconfirm # exe dans dist/
python installeur/essayer_exe.py                       # lance cet exe et convertit un fichier de chaque sorte (Fily fermé)
```

## Arborescence

- `src/` : packages Python.
  - `detection/` : vrai format par le contenu.
  - `formats/` : catalogue, familles, cibles.
  - `conversion/` : images, media (ffmpeg), donnees, documents, impression (BGCODE), archives, sous_titres
  - `web/` : app Flask et routes.
  - `mise_a_jour/` : mise à jour automatique depuis les versions GitHub (cherchée au lancement puis toutes les 6 heures, téléchargée pendant que Fily tourne, installée quand on redémarre depuis le message de la page (`maj.js`), sinon au lancement suivant).
  - `langue/` : Fily en anglais. Le code et les pages restent écrits en français, tout est traduit à la sortie (page rendue, script servi, réponse JSON) d'après `web/langues/en/*.txt`.
  - `fenetre/` : la fenêtre de Fily (pywebview avec WebView2), `preparer` puis `ouvrir` dans le fil principal ; si `preparer` renvoie False, Fily va dans le navigateur. La croix la cache (`_fermer`), un second lancement la rappelle (`rappeler`, `/api/montrer`).
  - `icone_tache/` : icône de Fily près de l'horloge (pystray) : Ouvrir et Quitter.
  - `parametres/` : réglages gardés dans `%LOCALAPPDATA%\Fily\parametres.json` (limite de 8 Go par fichier).
  - `conversion/allegement/` : page Alléger, une fonction par sorte de fichier (vidéo, son, PDF, Office, STL ; les images sont dans `conversion/images/`).
  - `conversion/infos/` : infos cachées d'une photo ou d'un PDF (page Identifier), retirées sans recompresser l'image.
  - `conversion/filigrane/` : texte ou logo posé sur des images et des PDF (page Filigrane) ; l'aperçu et la copie passent par `_poser`.
  - `conversion/retouche/` : recadrer, tourner, redimensionner, cacher une zone (page Retoucher) ; les rectangles sont en pixels de l'image entière, déjà tournée.
  - `conversion/lecture/` : lire le texte d'une image (page Texte) avec le moteur de Windows, appelé par `lire.ps1`.
  - `conversion/transcription/` : page Sous-titres, avec `whisper-cli.exe` (whisper.cpp, programme à part, partie facultative de l'installeur). Lui donner des chemins relatifs : il plante sur un accent. Texte incrusté : un fichier ASS (`_ecrire_ass`), le même pour l'aperçu et la vidéo.
  - `conversion/pdf/` : PDF en entrée, et la page PDF (`preparer_pdf`, `assembler_pdf`, et l'image d'une signature : `_poser_signature`, `signature_depuis_photo`). Tout appel à pdfium se fait sous `pdf.VERROU`.
  - `conversion/unreal/` : assets Unreal (.uasset) avec `fily-unreal.exe`, programme C# à part (CUE4Parse).
  - `telechargement/` : vidéo ou son depuis un lien, avec yt-dlp (programme à part, copié dans `%LOCALAPPDATA%\Fily`) et Deno (son moteur JavaScript, téléchargé au premier lien dans ce même dossier, empreinte vérifiée ; écarté : QuickJS, 10 s de plus par lien).
  - `fily/` : point d'entrée, et journal des erreurs (`%LOCALAPPDATA%\Fily\journal.txt`).
  - `version.py` : numéro de version, remplacé par le tag à la publication.
- `web/` : `langues/en/` (catalogues anglais), `templates/` (`index.html` porte le menu et assemble `pages/`) et `static/` (`css/` découpé par sujet et chargé dans un ordre fixe, `fonts/`, `img/`, et `js/` découpé en `commun/`, `convertir/` et `pages/` : outils, formats, atelier (commun à detourer et alleger), creation (fichier créé depuis une page), fichiers, conversion, liens, unreal, detourer, alleger, pdf, texte, signature (signer une page de la page PDF), couper, sous-titres, retoucher, filigrane, favoris (réglages gardés de la page Alléger), effets, menu, pages, parametres, actions, reprise, maj).
- `installeur/` : `Fily.spec`, `Fily.wxs` et ses images (`accueil.bmp`, `bandeau.bmp`), `recuperer_yt_dlp.py`, `recuperer_whisper.py`, `essayer_exe.py` et `generer_licences.py`.
- `licences/` : licences des composants embarqués, servies sur `/licences/` et installées avec Fily.
- `outils-unreal/` : projet C# de `fily-unreal` (CUE4Parse, comme FModel), publié dans `build/fily-unreal`.
- `outils/` : `lancer_interface.bat` (lance Fily depuis le code) ; `yt-dlp.exe` et `whisper/` y sont téléchargés, non versionnés.
- `tests/` : pytest, sans réseau, sauf `test_raw.py` (`-m reseau`, lancé aussi sur GitHub) qui télécharge de vraies photos RAW puis les efface.
- `.github/workflows/` : `tests.yml` sur chaque PR (sauf documentation seule et PR `dev` vers `main`), `publier.yml` sur un tag `vX.Y.Z`, qui essaie l'exe mais ne relance pas la suite : ne fusionner dans `dev` qu'une PR aux tests verts.

## Règles de code

- Une fonction par fichier, ré-exportée dans le `__init__.py` du package. On l'appelle par l'attribut du package (`donnees.lire_csv(...)`) pour que les tests puissent la remplacer. Les aides privées commencent par `_`.
- Ne jamais faire confiance à l'extension d'un fichier : on détecte le format par son contenu, et le serveur revérifie avant de convertir.
- Textes de l'interface et messages d'erreur en français, sans tiret long (—) ni point médian (·).
- Tout texte nouveau ou modifié (page, script, message d'erreur) demande sa traduction dans `web/langues/en/` : une ligne en français, une en anglais, une ligne vide ; variables `{0}`, `{1}` dans `messages.txt` et `pages.txt`, `${…}` tel quel dans `scripts.txt`. `tests/test_langue.py` échoue s'il en manque une. Une `<option>` traduite a toujours un `value`.
- Tout reste local : aucun appel réseau, sauf la recherche de mise à jour (au lancement puis toutes les 6 heures), la page Télécharger une vidéo (le site du lien, la mise à jour de yt-dlp, Deno au premier lien) le modèle IS-Net à la première image dont on enlève le fond et le modèle Whisper aux premiers sous-titres.
- Une nouvelle bibliothèque embarquée doit être ajoutée à `requirements.txt` et à `installeur/Fily.spec` (données et imports cachés). Vérifier ensuite l'exe, pas seulement les tests. Puis régénérer `licences/` (`python installeur/generer_licences.py`).
- Toute logique nouvelle et non triviale s'accompagne d'un test dans `tests/`.

## Flux de travail Git et GitHub

- Deux branches longues : `main` (ce qui est publié, les tags partent d'ici) et `dev` (intégration).
  Jamais de commit direct sur l'une ou l'autre.
- Chaque changement suit le même chemin, que l'agent fait lui-même avec `gh` :
  1. une issue qui décrit le besoin (`gh issue create`, étiquette `enhancement`, `bug` ou `documentation`) ;
  2. une branche partie de `dev`, nommée `feat/…`, `fix/…`, `docs/…` ou `chore/…` ;
  3. des commits en français qui citent l'issue (`Refs #N`) ;
  4. une PR vers `dev`, avec un résumé, la façon de tester et `Refs #N`.
- PR empilées (stacked PRs de GitHub) : à utiliser quand un changement dépend d'un autre pas encore fusionné, ou
  pour découper un gros changement en PR faciles à relire. Chaque branche part de la précédente et sa PR vise
  la branche du dessous. Outil : `gh stack` (`gh extension install github/gh-stack`) :
  `gh stack init --base dev branche1 branche2`, ou `gh stack link branche1 branche2` pour des branches déjà
  créées, puis `gh stack submit` ; `gh stack rebase` après une modification en bas de pile ;
  `gh stack merge` fusionne la pile de bas en haut.
- Fusion dans `dev` en commit de fusion (pas de squash, qui casse les piles), quand le propriétaire le demande.
  Les branches restent en place après la fusion, en local comme sur GitHub : ne jamais les supprimer.
- Quand `dev` est prêt : une PR `dev` vers `main` qui liste les `Closes #N` (les issues ne se ferment
  qu'en arrivant sur `main`, la branche par défaut), fusionnée elle aussi sur demande.
- Le travail en cours qui n'est pas prêt reste dans son issue (plan, avancement) ; les plans de `docs/` ne sont
  pas versionnés.

## Versions et journal

- Chaque changement notable s'ajoute à la section « Non publié » de `CHANGELOG.md`, dans le même commit.
- À la publication d'une version : renommer « Non publié » en `[X.Y.Z] - AAAA-MM-JJ`, ouvrir une nouvelle section « Non publié » vide, ajouter le lien en bas du fichier, commiter (par une PR vers `dev`, puis `dev` vers `main`), puis pousser le tag `vX.Y.Z` depuis `main`.
- Ne jamais pousser un tag de version sans demande explicite du propriétaire du projet.
