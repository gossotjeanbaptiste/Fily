# Fily

Convertisseur de fichiers **100 % local** (prononcé « faï-li »). Fily tourne sur votre ordinateur, s'ouvre dans le
navigateur, et vos fichiers ne quittent jamais la machine : pas de serveur distant, pas de connexion requise.

| Famille  | Entrées                                             | Sorties                                    |
|----------|-----------------------------------------------------|--------------------------------------------|
| Images   | PNG, JPG, WEBP, HEIC, GIF, BMP, TIFF, ICO           | PNG, JPG, WEBP, GIF, BMP, TIFF, ICO, PDF   |
| Audio    | MP3, WAV, FLAC, OGG, M4A, AAC, OPUS, WMA            | MP3, WAV, FLAC, OGG, M4A                   |
| Vidéo    | MP4, WEBM, MKV, MOV, AVI, WMV, FLV, M4V             | MP4, WEBM, MKV, MOV, AVI, GIF + audio      |
| Données  | CSV, JSON, XLSX                                     | CSV, JSON, XLSX                            |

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

```powershell
pip install pytest; python -m pytest -q
```

## Publier une version

Pousser un tag `vX.Y.Z` : GitHub Actions lance les tests, compile `Fily.exe` (PyInstaller, `installeur/Fily.spec`),
fabrique le `.msi` (WiX v5, `installeur/Fily.wxs`) et crée la version avec l'installeur et son empreinte SHA-256.

```powershell
git tag v1.0.0; git push origin v1.0.0
```
