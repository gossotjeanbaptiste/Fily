<p align="center">
  <img src=".github/readme/logo.svg" alt="Fily" width="128" height="128">
</p>

<h1 align="center">Fily</h1>

<p align="center">
  <b>Convertir ses fichiers sans les envoyer sur Internet.</b><br>
  Images, sons, vidéos, tableaux et documents convertis sur votre ordinateur,<br>
  plus le téléchargement de vidéos par lien et l'extraction d'assets Unreal Engine.
</p>

<p align="center">
  <img alt="Windows" src="https://img.shields.io/badge/Windows-.msi-0078d4?logo=windows&logoColor=white">
  <img alt="Python" src="https://img.shields.io/badge/Python-3.12-3776ab?logo=python&logoColor=white">
  <img alt="Flask" src="https://img.shields.io/badge/Flask-3-000000?logo=flask&logoColor=white">
  <img alt=".NET" src="https://img.shields.io/badge/.NET-10-512bd4?logo=dotnet&logoColor=white">
  <img alt="100 % local" src="https://img.shields.io/badge/Fichiers-100%20%25%20local-3e8e41">
  <img alt="Licence" src="https://img.shields.io/badge/Licence-PolyForm%20Noncommercial-blue">
  <img alt="Version" src="https://img.shields.io/github/v/release/gossotjeanbaptiste/Fily?label=Version&color=orange">
</p>

<p align="center">
  <img src=".github/readme/visuel.jpg" alt="Fily : tous tes fichiers, zéro Internet" width="860">
</p>

<p align="center">
  <img src=".github/readme/convertir.png" alt="La page Convertir de Fily : cinq fichiers convertis" width="860">
</p>

---

## À propos

**Fily** (prononcé « faï-li ») est un convertisseur de fichiers qui tourne entièrement sur votre ordinateur. Il
s'ouvre dans sa propre fenêtre et aucun fichier ne quitte la machine : pas de site en ligne, pas de compte, pas de
limite de taille ni de file d'attente. On glisse ses fichiers, on choisit le format, on récupère le résultat.

Fily ne se fie jamais à l'extension : il lit le contenu de chaque fichier pour savoir ce qu'il est vraiment. Une
photo JPG nommée `.png` est traitée comme un JPG, un fichier sans extension reçoit la sienne, et ce qui ne peut pas
être converti est refusé avec un message clair.

## Points forts

- **Tout en un glisser-déposer** : plusieurs fichiers à la fois, tous types mélangés. Chacun reçoit son format de
  sortie, son aperçu et son gain de poids, puis se télécharge seul ou dans une archive ZIP. Un menu par type choisit
  d'un coup le format de toutes les images, de toutes les vidéos…
- **Le vrai format, pas l'extension** : Fily reconnaît chaque fichier à ses premiers octets (`‰PNG`, `%PDF`,
  `OggS`, `ftyp`…), et le serveur revérifie avant chaque conversion.
- **Détourer une image** : la page Détourer enlève le fond toute seule et montre l'avant / après, sans envoyer l'image
  nulle part
- **Retoucher une image** : recadrer, tourner, redimensionner, ou cacher une zone en noir ou floutée.
- **Ajouter un filigrane** : un texte ou un logo sur des copies de vos images et de vos PDF, avec un aperçu exact.
- **Organiser des PDF** : fusionner, trier, tourner, retirer ou signer des pages, ajouter ou enlever un mot de passe.
- **Créer des sous-titres** : Fily écoute une vidéo ou un son, vous corrigez, et il écrit un SRT, un VTT, un texte ou la
  vidéo avec ses sous-titres.
- **Lire le texte d'une image** : une photo ou un PDF scanné devient du texte à corriger, un Word ou un PDF dont le
  texte se sélectionne.
- **Couper et assembler** : ne garder qu'un passage d'une vidéo ou d'un son, ou mettre plusieurs vidéos bout à bout, en
  vertical ou en carré si besoin.
- **Des conversions qui ont du sens** : une image ne devient qu'une autre image ou un PDF, un tableau qu'un autre
  tableau. Le serveur refuse le reste.
- **Télécharger une vidéo ou un son** : un lien YouTube, TikTok, Instagram, SoundCloud, Vimeo… (plus de mille
  sites), les qualités et les fps réellement disponibles, les playlists, puis l'envoi direct vers la conversion.
- **Assets Unreal Engine** : textures, modèles 3D et sons des `.uasset` de jeux Unreal, comme
  [FModel](https://github.com/4sval/FModel). Partie facultative à l'installation.
- **Identifier un fichier** : son vrai format, si son extension est juste, et en quoi il peut devenir, sans le
  convertir.
- **Retirer les infos cachées** : le lieu, l'auteur ou l'appareil notés dans une photo ou un PDF, sans recompresser
  l'image.
- **Textures de jeux DDS** : DXT1 à BC7, converties en PNG, JPG, WEBP…
- **En français ou en anglais** : pages, aide et messages d'erreur. Fily suit la langue de Windows, et le choix se change dans les
  Paramètres.
- **Une application de bureau** : un installeur `.msi` sans droits administrateur, raccourcis dans le menu Démarrer
  et sur le Bureau, et des **mises à jour automatiques** vérifiées par leur empreinte SHA-256.

## Formats

| Famille   | Entrées                                                     | Sorties                                        |
|-----------|-------------------------------------------------------------|------------------------------------------------|
| Images    | PNG, JPG, WEBP, HEIC, AVIF, GIF, BMP, TIFF, ICO, DDS, SVG, PSD, JXL, RAW (DNG, CR2, CR3, NEF, ARW) | PNG, JPG, WEBP, AVIF, GIF, BMP, TIFF, ICO, PDF |
| Audio     | MP3, WAV, FLAC, OGG, OPUS, M4A, AAC, WMA                     | MP3, WAV, FLAC, OGG, M4A                       |
| Vidéo     | MP4, WEBM, MKV, MOV, AVI, WMV, FLV, M4V, OGV                 | MP4, WEBM, MKV, MOV, AVI, GIF, et le son seul  |
| Données   | CSV, TSV, JSON, XLSX, XLSM, XLS, ODS, YAML, TOML, XML        | CSV, JSON, XLSX, et PDF pour un classeur (avec LibreOffice) |
| Documents | Word, HTML, Markdown, texte brut, EPUB (sans ses images)     | Word, PDF, HTML (avec son style), Markdown, texte brut |
| E-mails   | EML, MSG (Outlook)                                           | HTML, PDF, texte brut (pièces jointes listées) |
| Bureautique | DOC, ODT, RTF, PPTX, ODP (avec LibreOffice installé)       | PDF, PNG, JPG, WEBP (une image par page), et Word récent pour DOC, ODT et RTF |
| 3D        | STL, 3MF, OBJ, PLY, GLB, OFF                                 | STL, 3MF, OBJ, GLB, PLY                        |
| Impression 3D | BGCODE (Prusa)                                           | GCODE, PNG (image d'aperçu)                    |
| PDF       | PDF                                                          | PNG, JPG, WEBP (une image par page), texte brut, Word |
| Sous-titres | SRT, VTT, ASS, SSA                                         | SRT, VTT, ASS                                  |
| Archives  | ZIP, 7Z, TAR, TAR.GZ                                         | ZIP, TAR.GZ                                    |
| Unreal    | `.uasset`, `.umap` (avec leurs `.uexp`, `.ubulk`)            | selon le contenu : PNG, GLB, WAV ou JSON       |

Jusqu'à **8 Go par fichier**. La limite se désactive dans les **Paramètres** (roue dentée en haut à droite), qui
expliquent ce que ça implique : environ trois fois la taille du fichier en place sur le disque, plusieurs heures pour
un film qui doit être recompressé.

Les **Paramètres** règlent aussi l'encodage des vidéos : garder l'image d'origine sans réencodage quand le format
l'accepte (par défaut), ou choisir H.264, H.265 ou AV1, la qualité, et le processeur ou la carte graphique (NVIDIA, Intel ou AMD).

Une musique garde son titre, son artiste et son album. Sa pochette suit vers MP3, M4A et FLAC, pas vers OGG ni WAV.

Un PDF de plusieurs pages devient un `.zip` d'images (une par page, 150 dpi). En Word, il garde son texte et ses
paragraphes, pas sa mise en page (colonnes, tableaux, images) : Fily le signale sous le nom du fichier.

Un e-mail devient une page avec son sujet, son expéditeur, ses destinataires, sa date et son corps ; ses pièces jointes
sont listées, pas converties. La page HTML n'exécute aucun script et ne charge rien d'Internet (pas de pixel espion).

Un modèle 3D garde sa géométrie ; vers STL ou PLY, les objets d'une scène sont fusionnés. Les matériaux et textures
rangés à côté d'un OBJ ne sont pas lus : Fily ne lit que le fichier déposé.

Les documents bureautiques (Word ancien, OpenDocument, RTF, PowerPoint) passent par [LibreOffice](https://www.libreoffice.org),
s'il est installé sur le PC : Fily ne l'embarque pas et ne le télécharge pas. Chaque conversion se fait sans fenêtre, avec
un profil LibreOffice à part (macros coupées, liens vers des ressources extérieures bloqués). Sans LibreOffice, la ligne
du fichier dit où le trouver.

LibreOffice sert aussi à faire un PDF d'un Word récent, avec ses images, ses couleurs, ses en-têtes et ses colonnes, ou
d'un classeur (XLSX, XLSM, XLS, ODS). Sans lui, un classeur ne devient pas un PDF, et un Word en devient un sans sa mise
en page : Fily le signale sous le nom du fichier.

Pour une vidéo qui a plusieurs pistes, le bouton **Pistes** de sa ligne permet de choisir la piste vidéo, les pistes
audio et les sous-titres à garder (ou à incruster dans l'image). La meilleure qualité vidéo et audio y est signalée.

## Les pages

### Convertir

La page d'accueil. Déposez vos fichiers : Fily affiche leur vrai format, propose les sorties possibles et convertit
tout d'un clic. Un asset Unreal déposé ici renvoie vers sa page.

### Télécharger une vidéo

Collez un lien : Fily, grâce à [yt-dlp](https://github.com/yt-dlp/yt-dlp), liste les qualités et les fps
disponibles (le maximum est présélectionné) et récupère la vidéo en MP4, WEBM ou MKV, ou le son en MP3, M4A, WAV,
FLAC ou OGG, avec son titre, son artiste et sa pochette (sans pochette en WAV). Une playlist ajoute une ligne par
élément (200 au plus). Les contenus qui demandent une connexion au site ne sont pas récupérables : Fily n'utilise ni
compte ni cookies. À réserver à vos propres vidéos ou à du contenu libre de droits.

### Unreal

Fily lit les assets d'un jeu Unreal avec [CUE4Parse](https://github.com/FabianFG/CUE4Parse), la bibliothèque de
FModel, et sort chacun selon ce qu'il contient :

| L'asset contient | Fily sort                          |
|------------------|------------------------------------|
| une texture      | PNG, avec un aperçu                |
| un modèle 3D     | GLB (Blender, Visionneuse 3D)      |
| un son           | WAV                                |
| autre chose      | JSON lisible                       |

- Déposez chaque `.uasset` avec ses `.uexp` et `.ubulk` : les morceaux d'un même asset se regroupent tout seuls.
- La version d'Unreal du jeu (UE 5.4 par défaut) et son fichier `.usmap` valent pour toute la page. Les jeux en
  Unreal 5 ont souvent besoin du `.usmap` pour que leurs assets cuits soient lisibles.
- Jeu cuit (`Saved/Cooked/…`) : textures, modèles et sons. Fichiers de l'éditeur (`Content/`) : textures et sons ;
  les modèles s'exportent depuis Unreal. Les `.pak` chiffrés ne sont pas lisibles.

### Détourer

Déposez une ou plusieurs images : le fond est enlevé tout de suite, et la séparation entre avant et après se fait
glisser sur l'image. Le résultat est transparent (blanc en JPG, BMP et PDF). La première image demande une connexion,
le temps de récupérer le modèle (178 Mo) ; ensuite tout se fait hors ligne, en une seconde environ par image.

### Retoucher

Déposez une image, puis tirez les coins ou les bords du cadre pour la recadrer, librement ou aux proportions d'un carré, d'un
16:9 ou d'une photo d'identité. Tournez-la, retournez-la en miroir, donnez une largeur en pixels, et dessinez des rectangles
sur ce qui doit être caché : ce qu'ils couvrent n'est plus dans la copie. « Annuler » revient en arrière, geste par geste.
Le noir est le plus sûr : un flou se devine parfois.

### Filigrane

Déposez des images et des PDF, écrivez un texte (« Copie pour location ») ou choisissez un logo, puis sa position, son
opacité et sa taille. L'aperçu montre exactement le résultat, page par page. Fily crée des copies : les originaux ne
changent pas, et le texte d'un PDF reste sélectionnable. Un logiciel spécialisé peut retirer un filigrane, surtout d'un PDF.

### PDF

Déposez des PDF et des images : toutes leurs pages arrivent dans une grille. Glissez une page pour la déplacer, choisissez-en
une ou plusieurs pour les tourner, les retirer ou ne garder qu'elles, puis créez un seul PDF ou un PDF par page (`.zip`).

- Un PDF protégé demande son mot de passe ; recréé sans protection, il n'en a plus. Fily ne devine pas un mot de passe perdu.
- Le nouveau PDF peut être protégé à son tour (AES-256).
- Une image plus grande qu'une page A4 est ramenée à cette taille, sans perdre de pixels.
- Réorganiser un PDF signé annule sa signature : Fily le signale.
- **Signer** : choisissez une page (sinon la dernière s'ouvre), dessinez votre signature ou importez-en une photo, dont le papier
  disparaît, puis placez-la à la souris. « Garder ma signature sur ce PC » l'enregistre dans `%LOCALAPPDATA%\Fily` ; décocher
  l'efface. C'est l'image de votre signature, comme sur un papier scanné, pas une signature électronique certifiée.

### Texte

Page **Texte** : déposez une photo, un scan ou un PDF scanné. Fily montre chaque page à côté du texte lu, que vous
corrigez avant de le copier ou de créer un fichier : PDF avec texte sélectionnable, Word ou texte simple. Dans le PDF,
l'image ne change pas : le texte est posé dessus, invisible, corrections comprises. Une page de PDF qui a déjà son texte
n'est pas relue.

La lecture est faite par Windows, sans connexion, dans les langues installées sur votre PC (Paramètres de Windows, Heure
et langue, Langue et région). Elle ne lit pas l'écriture à la main, et une photo floue donne des erreurs.

### Couper

Déposez une vidéo ou un son, puis réglez le début et la fin du passage : avec les poignées de la frise, en écrivant les temps,
ou avec « Début ici » et « Fin ici » pendant la lecture. Le fichier garde son format (WMV, FLV, M4V et OGV deviennent un MP4 en
coupe précise).

- **Précis** : la vidéo est réencodée et commence à l'image exacte.
- **Rapide** : la qualité d'origine, en peu de temps, mais la vidéo peut commencer quelques secondes plus tôt.
- **Un son** est coupé à l'endroit choisi sans perdre en qualité.

Déposez **plusieurs vidéos** pour les mettre bout à bout, chacune avec son passage et dans l'ordre de la liste. Leurs formats,
tailles et sons peuvent être différents : Fily en fait un seul MP4, réencodé. L'image se recadre en vertical 9:16 ou en carré, en
choisissant la partie gardée, ou reste entière, avec des bandes noires si une vidéo n'a pas les proportions de la première. Chaque
vidéo peut être tournée, et le son gardé, remis à un niveau normal ou retiré. Ces réglages marchent aussi sur une seule vidéo.

Une vidéo que le navigateur ne sait pas lire (AVI, WMV…) est montrée par des images fixes.

### Alléger

Indiquez ce qu'un site demande : un poids maximum, les formats acceptés et, au besoin, un plus grand côté en pixels.
Fily choisit le format et la meilleure qualité qui respectent tout, et ne réduit les dimensions que si la qualité
devenait trop basse. Un fichier déjà conforme est laissé tel quel. Vos réglages se gardent sous un nom et se réappliquent
d'un clic.

- **Images, vidéos et sons** : dans un des formats cochés. Une vidéo est encodée deux fois, pour viser le poids juste.
- **PDF, Word, PowerPoint, Excel, OpenDocument** : ils gardent leur format et leur texte, seules leurs images sont
  recompressées. Un document signé est refusé, l'alléger annulerait sa signature.
- **STL** : écrit en texte, il devient binaire, avec les mêmes triangles.

Les images animées, les textes, les e-mails, les anciens formats Office et les autres modèles 3D ne sont pas allégés.

### Sous-titres

Page **Sous-titres** : déposez une vidéo ou un son, choisissez la langue parlée (ou laissez Fily la trouver) et lancez
l'écoute. Relisez ensuite ligne par ligne, puis créez un fichier SRT, VTT ou texte, ou la vidéo avec une piste de
sous-titres à activer dans le lecteur : l'image et le son sont copiés sans perte (MP4, MOV, WEBM et MKV gardent leur
format, les autres passent en MKV).

Le texte peut aussi être **incrusté** dans l'image : il se voit partout, même sur les réseaux sociaux, mais ne s'enlève plus. Taille,
couleur, contour ou bande noire et position se règlent sur un aperçu. La vidéo est réencodée en MP4.

La voix ne quitte pas le PC : c'est [whisper.cpp](https://github.com/ggml-org/whisper.cpp) qui écoute. Son modèle est
récupéré une seule fois. Pour 3 minutes de voix sur un PC portable récent (Core Ultra 5 125H) :

| Écoute | Modèle | Temps mesuré |
| ------ | ------ | ------------ |
| Rapide | 190 Mo | 42 s         |
| Précis | 570 Mo | 3 min 33     |

### Identifier

Déposez un fichier au nom douteux ou sans extension : Fily dit son vrai format, lu dans son contenu, si son
extension est juste (« C'est un PNG, nommé .jpg ») et vers quels formats il peut le convertir.

Pour une photo (JPG, PNG, WEBP, HEIC, AVIF) ou un PDF, Fily montre aussi les infos cachées : lieu GPS, auteur, appareil
et numéro de série, dates, logiciel, titre et commentaires. Décochez celles à garder, et Fily crée une copie sans les
autres. L'image n'est pas recompressée, son sens et ses couleurs sont gardés, et l'original ne change pas. Fily relit la
copie avant de la donner. Les noms des auteurs de commentaires écrits dans un PDF ne sont pas retirés.

## Installation

1. Télécharger `Fily-<version>.msi` dans les [**versions**](https://github.com/gossotjeanbaptiste/Fily/releases) et
   le lancer. L'installation se fait pour votre compte, sans droits administrateur (Windows peut afficher « éditeur
   inconnu » : l'installeur n'est pas signé).
2. L'écran **Installation personnalisée** permet de décocher **Assets Unreal** (environ 50 Mo) et **Sous-titres
   automatiques** (environ 11 Mo) : leur page est alors masquée. Pour les ajouter plus tard, relancer l'installeur, ou Paramètres > Applications > Fily > Modifier.
3. Ouvrir **Fily** depuis le menu Démarrer ou le Bureau : il s'ouvre dans sa fenêtre (ou dans le navigateur si WebView2
   manque à Windows). La croix cache la fenêtre, Fily reste près de l'horloge ; le bouton **Quitter** l'arrête.

Les **mises à jour s'installent toutes seules** : pendant que Fily est ouvert, il demande à GitHub la dernière version,
télécharge le `.msi` et vérifie son empreinte SHA-256. Il l'installe au lancement suivant et se relance. Sans connexion,
il marche normalement.

## Confidentialité

Le serveur de Fily écoute sur `127.0.0.1:47815` uniquement et refuse les requêtes venues d'autres sites. Les
fichiers convertis sont effacés à la fermeture. Fily ne contacte Internet que dans quatre cas : la recherche de mise à
jour, au lancement puis toutes les 6 heures (GitHub), la page Télécharger une vidéo (le site du lien, la mise à jour de yt-dlp une fois
par jour, et l'outil Deno récupéré au premier lien), la première image dont on enlève le fond (le modèle IS-Net,
178 Mo, sur GitHub ; l'image reste sur le PC) et les premiers sous-titres (le modèle Whisper, 190 ou 570 Mo, sur
Hugging Face ; la voix reste sur le PC).

Les erreurs sont notées dans `%LOCALAPPDATA%\Fily\journal.txt`, sur votre PC (1 Mo au plus) : ce fichier aide à comprendre une
conversion ratée. Il peut contenir des noms de fichiers et n'est jamais envoyé.

## Pour les développeurs

Lancer Fily depuis le code (Python 3.12 ou plus, et le [SDK .NET 10](https://dotnet.microsoft.com/download) pour la
page Unreal) :

```powershell
pip install -r requirements.txt
dotnet publish outils-unreal -c Release -o build/fily-unreal
python fily.py
```

`outils\lancer_interface.bat` fait la même chose en un double-clic. Tests :

```powershell
pip install pytest
python -m pytest
```

Organisation du code (une fonction par fichier) :

```
fily.py              lanceur
src/fily/            démarrage : serveur local, ouverture de la fenêtre
src/fenetre/         fenêtre de Fily (pywebview, WebView2) ; à défaut, le navigateur
src/formats/         familles, extensions acceptées, formats de sortie autorisés
src/detection/       vrai format d'un fichier d'après son contenu
src/conversion/      images/, media/ (ffmpeg), donnees/, documents/, impression/ (BGCODE), unreal/ (fily-unreal.exe)
src/telechargement/  vidéo ou son depuis un lien (yt-dlp)
src/mise_a_jour/     mise à jour automatique depuis les versions GitHub
src/web/             serveur Flask : creer_app, routes/ (une route par fichier)
web/                 templates/ (HTML) et static/ (CSS, JavaScript, polices)
outils-unreal/       programme C# fily-unreal (CUE4Parse)
installeur/          Fily.spec (PyInstaller), Fily.wxs (WiX), yt-dlp, whisper et licences
licences/            licences des composants embarqués
tests/
```

Pousser un tag `vX.Y.Z` déclenche GitHub Actions, qui teste, compile `fily-unreal`, récupère yt-dlp, fabrique le
`.msi` (PyInstaller puis WiX v5) et le publie dans une version avec son empreinte SHA-256. Les règles du dépôt
(branches, PR, journal des versions) sont dans [**AGENTS.md**](AGENTS.md), et l'historique dans
[**CHANGELOG.md**](CHANGELOG.md).

## Crédits & Licences

- Fily est publié sous licence **[PolyForm Noncommercial 1.0.0](https://polyformproject.org/licenses/noncommercial/1.0.0)**
  (voir [LICENSE.md](LICENSE.md)). Vous pouvez l'utiliser, le modifier et le partager **sans but commercial**, en
  gardant la mention de copyright. **Toute vente ou tout usage commercial est réservé à son auteur**,
  **Jean-Baptiste GOSSOT** ([portfolio](https://gossotjeanbaptiste.github.io)).
- Il embarque [ffmpeg](https://ffmpeg.org/) (GPL 3, par [imageio-ffmpeg](https://github.com/imageio/imageio-ffmpeg)),
  [yt-dlp](https://github.com/yt-dlp/yt-dlp) (Unlicense), [CUE4Parse](https://github.com/FabianFG/CUE4Parse)
  (Apache 2.0) et, récupéré au premier lien, [Deno](https://github.com/denoland/deno) (MIT) et, à la première image détourée, [IS-Net](https://github.com/xuebinqin/DIS) (Apache 2.0 ; images d'entraînement réservées au non commercial), ainsi que [OpenCV](https://opencv.org/), [Flask](https://flask.palletsprojects.com/), [Pillow](https://python-pillow.org/),
  [pillow-heif](https://github.com/bigcat88/pillow_heif), [openpyxl](https://openpyxl.readthedocs.io/),
  [xhtml2pdf](https://github.com/xhtml2pdf/xhtml2pdf), [python-docx](https://github.com/python-openxml/python-docx),
  [pypdfium2](https://github.com/pypdfium2-team/pypdfium2) (le moteur PDF de Chrome), [resvg-py](https://github.com/baseplate-admin/resvg-py) (SVG),
  [imagecodecs](https://github.com/cgohlke/imagecodecs) (JPEG XL), [xlrd](https://github.com/python-excel/xlrd) (XLS),
  [olefile](https://github.com/decalage2/olefile) (e-mails Outlook), [trimesh](https://github.com/mikedh/trimesh) et
  [networkx](https://github.com/networkx/networkx) (modèles 3D), [rawpy](https://github.com/letmaik/rawpy) et LibRaw (photos RAW, LGPL-2.1),
  [Markdown](https://python-markdown.github.io/) et la police [Geist](https://vercel.com/font), chacun sous sa
  propre licence.
- Le texte de toutes ces licences est dans [`licences/`](licences/LISEZMOI.md), installé avec Fily et accessible
  par le lien « Licences des composants » de la page Convertir. Après un changement de dépendance :
  `python installeur/generer_licences.py`.
- Fily n'est affilié ni à Epic Games (Unreal Engine), ni aux sites dont il télécharge les vidéos.
