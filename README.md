# Fily

Convertisseur de fichiers **100 % local** (prononcé « faï-li »). Fily tourne sur votre ordinateur, s'ouvre dans le
navigateur, et vos fichiers ne quittent jamais la machine : pas de serveur distant, pas de connexion requise.
Une deuxième page, **Télécharger une vidéo**, récupère une vidéo ou un son à partir d'un lien, et une troisième,
**Unreal**, sort les textures, modèles 3D et sons des assets de jeux Unreal Engine (voir plus bas).

| Famille  | Entrées                                             | Sorties                                    |
|----------|-----------------------------------------------------|--------------------------------------------|
| Images    | PNG, JPG, WEBP, HEIC, AVIF, GIF, BMP, TIFF, ICO, DDS (textures de jeux) | PNG, JPG, WEBP, AVIF, GIF, BMP, TIFF, ICO, PDF |
| Audio     | MP3, WAV, FLAC, OGG, OPUS, M4A, AAC, WMA           | MP3, WAV, FLAC, OGG, M4A                   |
| Vidéo     | MP4, WEBM, MKV, MOV, AVI, WMV, FLV, M4V, OGV       | MP4, WEBM, MKV, MOV, AVI, GIF + audio      |
| Données   | CSV, JSON, XLSX                                    | CSV, JSON, XLSX                            |
| Documents | Markdown, texte brut                               | page HTML (avec son style), PDF, Word      |

Chaque famille ne sort jamais de sa famille : une image ne devient qu'une autre image ou un PDF, un tableau qu'un
autre tableau, etc. Le serveur refuse toute autre demande.

## Le vrai format, pas l'extension

Fily ne fait jamais confiance à l'extension : il ouvre chaque fichier et lit ses premiers et derniers octets
(signatures comme `‰PNG`, `%PDF`, `OggS`, `PK` pour les ZIP, `ftyp` pour MP4/HEIC). Une photo JPG nommée `.png` est
traitée comme un JPG, un fichier sans extension reçoit la sienne, et une archive ZIP est refusée avec un message clair.
Le texte (CSV, JSON, Markdown) n'a pas de signature : il est reconnu à sa forme, l'extension servant seulement à
départager un CSV, un Markdown et un texte brut qui se ressemblent.

## Télécharger une vidéo ou un son

La page **Télécharger une vidéo** accepte un lien YouTube, TikTok, Instagram, X, SoundCloud, Vimeo… (plus de mille
sites, grâce à [yt-dlp](https://github.com/yt-dlp/yt-dlp), embarqué comme programme à part).

- Fily affiche les qualités **réellement disponibles** et, pour chacune, les **fps** possibles (une 4K peut exister
  en 60 et en 30 fps) ; le maximum est présélectionné.
- Formats : MP4, WEBM, MKV pour la vidéo ; MP3, M4A, WAV, FLAC, OGG pour le son.
- Une playlist ajoute une ligne par élément (200 au plus), avec un format commun au choix.
- Un fichier récupéré peut être envoyé à la page Convertir (vers GIF, AVI, MOV…), avec les mêmes garde-fous.
- Les contenus qui demandent une connexion au site ne sont pas récupérables : Fily n'utilise ni compte ni cookies.

Cette page est la seule qui contacte Internet (le site du lien) ; yt-dlp se met à jour depuis GitHub une fois par
jour. À réserver à vos propres vidéos ou à du contenu libre de droits.

## Installer

Téléchargez `Fily-X.Y.Z.msi` dans les [versions](https://github.com/gossotjeanbaptiste/fily/releases) et lancez-le :
installation pour votre compte, sans droits administrateur, raccourcis dans le menu Démarrer et sur le Bureau.
Le bouton **Quitter** de l'interface arrête Fily.

## Assets Unreal Engine

La page **Unreal** lit les assets d'un jeu Unreal (`.uasset`, `.umap`), comme
[FModel](https://github.com/4sval/FModel), avec la même bibliothèque,
[CUE4Parse](https://github.com/FabianFG/CUE4Parse) (programme à part, `fily-unreal.exe`).
Cette partie (environ 50 Mo) est facultative : l'installeur propose de la décocher, et la page Unreal est alors masquée.
Pour l'ajouter plus tard : relancer l'installeur, ou Paramètres > Applications > Fily > Modifier.

| L'asset contient | Fily sort |
|------------------|-----------|
| une texture      | PNG       |
| un modèle 3D     | GLB (Blender, Visionneuse 3D) |
| un son           | WAV       |
| autre chose      | JSON lisible |

- Déposez chaque `.uasset` avec ses `.uexp` et `.ubulk` : les morceaux d'un même asset se regroupent tout seuls.
- La version d'Unreal du jeu (UE 5.4 par défaut) et son fichier `.usmap` valent pour toute la page. Les jeux en
  Unreal 5 ont souvent besoin du `.usmap` pour que leurs assets cuits soient lisibles.
- Jeu cuit (`Saved/Cooked/…`) : textures, modèles et sons. Fichiers de l'éditeur (`Content/`) : textures et sons ;
  les modèles s'exportent depuis Unreal. Les `.pak` chiffrés ne sont pas lisibles.

## Licences

Fily embarque ffmpeg (GPL 3), yt-dlp (Unlicense), CUE4Parse (Apache 2.0) et des bibliothèques Python et .NET, chacun
sous sa licence. Leurs textes sont dans [`licences/`](licences/LISEZMOI.md), installé avec Fily et ouvert par le lien
« Licences des composants » de la page Convertir. Après un changement de dépendance :
`python installeur/generer_licences.py`.

## Depuis le code

```powershell
pip install -r requirements.txt
dotnet publish outils-unreal -c Release -o build/fily-unreal   # page Unreal (.NET 10)
python fily.py
```

Le serveur écoute sur `http://127.0.0.1:47815` uniquement et refuse les requêtes venues d'autres sites.

**Mises à jour automatiques** (version installée seulement, comme LMAgent et MyCMS) : au lancement, Fily demande à
GitHub la dernière version publiée. Si elle est plus récente, il télécharge le `.msi`, vérifie son empreinte SHA-256,
l'installe avec la barre de progression de Windows et se relance. Avec la page Télécharger une vidéo, c'est la
seule connexion de Fily à Internet ; sans connexion, il démarre normalement.

Organisation du code (une fonction par fichier, comme LMAgent) :

```
fily.py              lanceur (comme « python src »)
src/fily/            démarrage : serveur local, ouverture du navigateur
src/formats/         familles, extensions acceptées, formats de sortie autorisés
src/detection/       vrai format d'un fichier d'après son contenu
src/conversion/      images/, media/ (ffmpeg), donnees/ (CSV, JSON, XLSX), documents/ (Markdown, texte),
                     unreal/ (assets Unreal avec fily-unreal.exe)
src/telechargement/  vidéo ou son depuis un lien (yt-dlp, copié dans %LOCALAPPDATA%\Fily pour se mettre à jour)
src/mise_a_jour/     mise à jour automatique de Fily depuis les versions GitHub
src/web/             serveur Flask : creer_app, routes/ (une route par fichier)
web/                 templates/ (HTML) et static/ (CSS, JavaScript, polices, icône)
installeur/          Fily.spec (PyInstaller), Fily.wxs (WiX), recuperer_yt_dlp.py (yt-dlp.exe vérifié, avant le build)
outils-unreal/       programme C# fily-unreal (CUE4Parse), publié dans build/fily-unreal
outils/              lancer_interface.bat (lance Fily depuis le code)
tests/
```

```powershell
pip install pytest; python -m pytest -q
```

## Publier une version

Pousser un tag `vX.Y.Z` : GitHub Actions lance les tests, compile `Fily.exe` (PyInstaller, `installeur/Fily.spec`),
fabrique le `.msi` (WiX v5, `installeur/Fily.wxs`) et crée la version avec l'installeur et son empreinte SHA-256.

```powershell
git tag v1.0.0; git push origin v1.0.0
```
