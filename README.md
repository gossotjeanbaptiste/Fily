# Fily

Convertisseur de fichiers **100 % local** (prononcé « faï-li »). Fily tourne sur votre ordinateur, s'ouvre dans le
navigateur, et vos fichiers ne quittent jamais la machine : pas de serveur distant, pas de connexion requise.

| Famille  | Entrées                                             | Sorties                                    |
|----------|-----------------------------------------------------|--------------------------------------------|
| Images    | PNG, JPG, WEBP, HEIC, AVIF, GIF, BMP, TIFF, ICO    | PNG, JPG, WEBP, AVIF, GIF, BMP, TIFF, ICO, PDF |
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

## Installer

Téléchargez `Fily-X.Y.Z.msi` dans les [versions](https://github.com/gossotjeanbaptiste/fily/releases) et lancez-le :
installation pour votre compte, sans droits administrateur, raccourcis dans le menu Démarrer et sur le Bureau.
Le bouton **Quitter** de l'interface arrête Fily.

## Depuis le code

```powershell
pip install -r requirements.txt
python fily.py
```

Le serveur écoute sur `http://127.0.0.1:47815` uniquement et refuse les requêtes venues d'autres sites.

**Mises à jour automatiques** (version installée seulement, comme LMAgent et MyCMS) : au lancement, Fily demande à
GitHub la dernière version publiée. Si elle est plus récente, il télécharge le `.msi`, vérifie son empreinte SHA-256,
l'installe avec la barre de progression de Windows et se relance. C'est la seule connexion de Fily à Internet ;
sans connexion, il démarre normalement.

Organisation du code (une fonction par fichier, comme LMAgent) :

```
fily.py              lanceur (comme « python src »)
src/fily/            démarrage : serveur local, ouverture du navigateur
src/formats/         familles, extensions acceptées, formats de sortie autorisés
src/detection/       vrai format d'un fichier d'après son contenu
src/conversion/      images/, media/ (ffmpeg), donnees/ (CSV, JSON, XLSX), documents/ (Markdown, texte)
src/web/             serveur Flask : creer_app, routes/ (une route par fichier)
web/                 templates/ (HTML) et static/ (CSS, JavaScript, polices, icône)
installeur/          Fily.spec (PyInstaller) et Fily.wxs (WiX)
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
