# Journal des versions

Toutes les évolutions notables de Fily. Une section par version publiée (tag `vX.Y.Z`), la plus récente en haut.
Les changements pas encore publiés vont dans « Non publié ».

## Non publié

## [1.14.1] - 2027-01-01

### Corrigé
- Cartes NVIDIA GTX (séries 700, 900 et 1000) annoncées « non compatibles » : leur pilote s'arrête avant la version que notre ffmpeg exige. Fily passe maintenant par l'encodeur de Windows, en H.264 et H.265 (vers un MKV, le processeur s'en charge). Si rien ne marche à cause du pilote, les Paramètres le disent.

## [1.14.0] - 2026-12-31

### Ajouté
- Mise à jour prête : Fily le dit en bas à droite et propose de redémarrer pour l'installer, ou plus tard (une ligne « Mettre à jour » reste alors dans le menu). Si un travail est en cours ou si des fichiers convertis ne sont pas encore enregistrés, le redémarrage attend.

### Modifié
- Fily cherche une nouvelle version au lancement, puis toutes les 6 heures tant qu'il tourne : la croix ne fait que cacher sa fenêtre, il pouvait garder longtemps une ancienne version.

## [1.13.0] - 2026-12-31

### Ajouté
- Fily s'ouvre dans sa propre fenêtre, sans onglets ni barre d'adresse. La croix cache la fenêtre sans couper les conversions : Fily reste près de l'horloge, et le relancer ramène la fenêtre. Si WebView2 manque à Windows, Fily s'ouvre dans le navigateur, comme avant.

### Modifié
- Une notification de Windows prévient à la fin d'un travail de plus de 30 secondes dès que vous regardez autre chose, sans réglage à activer. Un clic dessus ramène Fily.

### Corrigé
- La page ne défile plus sous l'animation d'ouverture.

## [1.12.1] - 2026-12-31

### Modifié
- Démarrage : Fily s'ouvre plus de deux secondes plus tôt. La page s'affiche dès qu'il est prêt, et vérifier qu'il n'est pas déjà ouvert ne prend plus deux secondes.

## [1.12.0] - 2026-12-31

### Ajouté
- Paramètres : choisissez combien de fichiers Fily traite à la fois, jusqu'à la moitié des cœurs du PC. Au départ, c'est deux à partir de 8 cœurs, un seul en dessous. Un lot de photos, de sons ou de documents va nettement plus vite.

### Modifié
- La jauge « Ménager le PC » vaut maintenant pour toutes les conversions vidéo et son en cours ensemble, et non pour chacune.

## [1.11.2] - 2026-12-28

### Corrigé
- Un JSON, YAML, TOML ou XML converti en CSV ou en XLSX : les champs à côté de la liste, qui n'ont pas leur place dans le tableau, sont signalés sous le nom du fichier au lieu de disparaître sans un mot.
- Un petit YAML dont les références s'emboîtent est refusé avec un message clair, au lieu de remplir le disque.
- Page Identifier : la copie d'une photo HEIC ou AVIF ne garde plus le morceau abîmé qui peut traîner à la fin du fichier.
- Page Alléger en anglais : les favoris fournis avec Fily reviennent bien en français quand on change de langue.

## [1.11.1] - 2026-12-27

### Corrigé
- Le pied de page reste tout en bas de la fenêtre quand la page est courte.

## [1.11.0] - 2026-12-26

### Ajouté
- Page Retoucher : recadrez une image (librement, en carré, en 16:9 ou aux proportions d'une photo d'identité), tournez-la, retournez-la en miroir, choisissez sa largeur en pixels et cachez des zones, en noir ou floutées. L'original ne change pas.
- Page Couper : mettez plusieurs vidéos bout à bout, chacune avec son passage, dans l'ordre que vous voulez. L'image se recadre en vertical 9:16 ou en carré, se tourne, et le son peut être gardé, remis à un niveau normal ou retiré.
- Page PDF : signez une page. La signature se dessine ou vient d'une photo (le papier disparaît), se place à la souris, et peut être gardée sur ce PC. C'est une image, pas une signature électronique certifiée.
- Page Sous-titres : le texte peut être incrusté dans la vidéo, donc visible partout. Taille, couleur, fond et position se règlent sur un aperçu.
- Fily en anglais : pages, aide, messages d'erreur, notifications et icône près de l'horloge. La langue se choisit dans les Paramètres ; au premier lancement, c'est celle de Windows (français, ou anglais pour toutes les autres).

### Corrigé
- Page Couper : la taille affichée pour une vidéo filmée debout est la bonne.
- Menu : les titres de groupe sont plus clairs, donc plus faciles à lire.

## [1.10.1] - 2026-12-26

### Modifié
- Le menu des pages est entouré d'un cadre arrondi, comme l'était la barre du haut, et tient en entier sur un écran bas.

## [1.10.0] - 2026-12-26

### Ajouté
- Page Filigrane : un texte ou un logo sur des copies de vos images et de vos PDF, répété partout, au centre ou en bas à droite, avec un aperçu exact.
- Page Alléger : gardez vos réglages sous un nom (« Vidéo pour Discord ») et réappliquez-les d'un clic.

### Modifié
- L'installeur montre le logo de Fily sur ses écrans.
- Les pages sont dans un menu à gauche, rangées par sujet. Un bouton le réduit en icônes, et il s'ouvre par-dessus la page sur une fenêtre étroite.

## [1.9.1] - 2026-12-25

### Corrigé
- Page Identifier : une photo coupée ou abîmée donne un message clair au lieu d'une erreur interne.

## [1.9.0] - 2026-12-25

### Ajouté
- Page PDF : déposez des PDF et des images, toutes leurs pages arrivent dans une grille. Glissez-les pour les réordonner, tournez-les, retirez-les ou ne gardez que certaines, puis créez un seul PDF ou un PDF par page. Fily ouvre un PDF protégé avec son mot de passe, et peut en mettre un au nouveau. Rien du contenu des pages retirées ne reste dans le fichier créé.
- Page Couper : choisissez le début et la fin du passage à garder dans une vidéo ou un son, avec la lecture sous les yeux. Une vidéo se coupe à l'endroit exact (réencodée) ou rapidement (qualité d'origine, elle peut commencer quelques secondes plus tôt). Un son garde toujours sa qualité d'origine, son titre et sa pochette.
- Nouveaux formats sur la page Convertir :
  - YAML, TOML et XML vers JSON (toute la structure est gardée), CSV et XLSX (quand le fichier contient une liste) ;
  - livres EPUB vers PDF, Word, HTML, Markdown et texte, sans leurs images ;
  - sous-titres SRT, VTT, ASS et SSA entre eux ;
  - archives 7Z, TAR et TAR.GZ vers ZIP, et ZIP vers TAR.GZ, avec leurs dossiers et leurs dates.
- Page Identifier : elle montre les infos cachées d'une photo ou d'un PDF (lieu GPS, auteur, appareil, dates, logiciel, titre) et crée une copie sans celles que vous cochez. La photo n'est pas recompressée : l'image reste la même au pixel près. JPG, PNG, WEBP, HEIC, AVIF et PDF, auteurs et dates des commentaires compris.
- Page Texte : une photo, un scan ou un PDF scanné devient du texte. Corrigez-le à côté de l'image, copiez-le, ou créez un PDF dont le texte se sélectionne, un Word ou un fichier texte. La lecture est faite par Windows, sans connexion, dans les langues installées sur le PC.
- Page Sous-titres : Fily écoute une vidéo ou un son, sur votre PC, et écrit ce qui est dit. Corrigez les lignes, puis créez un fichier SRT, VTT ou texte, ou la vidéo avec des sous-titres à activer dans le lecteur. Deux écoutes au choix, Rapide (190 Mo) et Précis (570 Mo), téléchargées une seule fois. L'installeur permet de ne pas installer cette partie.

### Corrigé
- Deux PDF convertis en même temps ne risquent plus de fermer Fily.
- CSV : une cellule avec des guillemets doublés loin dans le fichier n'est plus coupée en deux colonnes.
- JSON, YAML, TOML et XML vers CSV ou XLSX : un objet dont la seule liste est vide, ou ne contient que des valeurs, donne une ligne au lieu d'un tableau vide ou d'un refus.
- Enlever le fond : deux images lancées ensemble à la première utilisation ne se gênent plus pendant le téléchargement du modèle.
- Page Unreal : la liste des versions ne passe plus sur le champ du fichier .usmap.
- Page Formats : deux cartes côte à côte ont la même hauteur.

## [1.8.0] - 2026-12-25

### Ajouté
- Page Alléger : elle accepte aussi les vidéos (MP4, WEBM, MOV, MKV), les sons (MP3, M4A, OGG), les PDF, les documents Word, PowerPoint, Excel et OpenDocument, et les STL. Le débit d'une vidéo ou d'un son est calculé pour tenir dans le poids ; dans un document, seules les images sont recompressées, le texte ne change pas. Changer une exigence ne refait que les fichiers qu'elle concerne.

### Modifié
- Page Alléger : le fichier obtenu finit par « -allege » au lieu de « -allegee ».

## [1.7.0] - 2026-12-25

### Ajouté
- Page Détourer : déposez des images, Fily enlève leur fond tout seul et montre l'avant / après, dont la séparation se fait glisser sur l'image. Fond transparent en PNG, WEBP, AVIF, TIFF, GIF et ICO, blanc en JPG, BMP et PDF. Tout se fait sur le PC ; seul le modèle (IS-Net, 178 Mo) est récupéré sur Internet, à la première image.
- Page Alléger : indiquez ce qu'un site demande (un poids maximum, les formats acceptés, un plus grand côté en pixels), et Fily trouve la meilleure qualité qui respecte tout parmi JPG, PNG, WEBP, AVIF et PDF, avec l'avant / après. Une image déjà conforme n'est pas touchée, et Fily le dit quand c'est impossible.

### Corrigé
- Un PDF de plusieurs pages converti en images se télécharge bien en .zip : il portait l'extension de l'image, et Windows ne pouvait pas l'ouvrir.
- Un classeur Excel qui note mal sa propre taille ne donne plus un tableau vide.
- PDF créé depuis un texte, un e-mail, une page web ou du Markdown : le polonais, le russe, le grec… s'écrivent, au lieu de carrés noirs. Le japonais, le chinois et les emojis manquent encore.
- Un gros texte qui commence par « [ » (journal, discussion WhatsApp exportée) n'est plus pris pour du JSON.
- Vidéo sans durée connue, comme celles enregistrées par un navigateur : la croix et « Quitter » arrêtent vraiment la conversion.
- Page web vers Word : le texte autour d'un tableau placé dans un autre n'est plus perdu.
- GIF et WEBP animés : chaque image garde sa durée.
- Un JSON en UTF-16 (PowerShell) est accepté.
- E-mails : la date s'affiche à l'heure du PC, pour les .eml comme pour les .msg.
- Un nom de fichier très long ne fait plus échouer la conversion.
- CSV : une colonne sans titre s'appelle « colonne_2 » et non plus « (2) ».
- Deux réglages enregistrés au même instant ne se perdent plus.
- Un lien mal écrit donne un message clair, et deux fichiers dont les noms ne diffèrent que par une majuscule ne s'écrasent plus à l'ouverture du .zip.

### Interne
- Avant chaque publication, le vrai Fily.exe est lancé et convertit un fichier de chaque sorte.

## [1.6.0] - 2026-12-25

### Ajouté
- Encodage des vidéos avec une puce graphique Intel (Quick Sync), en H.264, H.265 et AV1, comme avec une carte NVIDIA. Les quatre niveaux de qualité sont alignés sur ceux du processeur.
- Encodage des vidéos avec une carte ou une puce AMD, pas encore essayé sur un vrai PC AMD : qualité estimée, et le processeur prend le relais si elle refuse.

## [1.5.0] - 2026-12-24

### Ajouté
- Avec LibreOffice installé, un ancien Word (DOC), un ODT ou un RTF devient un Word récent (DOCX), et un classeur (XLSX, XLSM, XLS, ODS) devient un PDF.
- Un son téléchargé depuis un lien a maintenant son titre, son artiste et sa pochette (sans pochette en WAV).
- Un menu au-dessus de la liste change d'un coup le format de toutes les images, de toutes les vidéos… Un fichier déjà dans ce format est laissé tel quel.

### Modifié
- Word vers PDF : LibreOffice s'en charge s'il est installé, et le PDF garde les images, les couleurs, les en-têtes et les colonnes. Sans lui, Fily dit que la mise en page est perdue.

### Corrigé
- Un ancien Word qui contient un tableau Excel, ou une police comme Franklin Gothic Book, n'est plus pris pour un classeur.
- Musiques : la pochette n'est plus perdue vers MP3, M4A et FLAC. Un OGG ou un OPUS garde aussi son titre, son artiste et son album.
- Télécharger un son en OGG fonctionne : ce choix échouait toujours.

## [1.4.0] - 2026-12-24

### Ajouté
- Impression 3D : un fichier BGCODE (Prusa) se convertit en GCODE lisible, avec ses réglages et ses aperçus, ou en PNG (sa plus grande image d'aperçu). Un fichier abîmé est refusé.

### Modifié
- Installeur plus léger : environ 150 Mo au lieu de 190. Il est mieux compressé, et Deno, l'outil utile pour YouTube, n'y est plus : Fily le récupère une seule fois, au premier lien (44 Mo, empreinte vérifiée). S'il ne peut pas être récupéré, les liens marchent sans lui, avec moins de qualités proposées sur YouTube.

### Corrigé
- Photos de téléphone : une photo prise debout ne sort plus couchée.
- Images en gris 16 bits (scanners, radios) : elles gardent leurs niveaux au lieu de sortir blanches.
- TIFF de plusieurs pages vers PDF : toutes les pages y sont, pas seulement la première.
- PDF vers image : les champs remplis d'un formulaire apparaissent.
- ODS : une colonne sans titre à droite du tableau n'est plus perdue (elle s'appelle « colonne_N »).
- Vidéos au son 5.1 de film (AC3) vers WEBM : la conversion n'échoue plus.
- Vidéos de largeur ou de hauteur impaire (captures d'écran) vers MP4, MOV et MKV : la conversion n'échoue plus. Un pixel de bord est coupé quand la vidéo est réencodée.
- E-mail en HTML : la page ne peut plus renvoyer vers un site dès son ouverture.
- Quitter arrête aussi la conversion ou le téléchargement en cours : ffmpeg continuait tout seul après la fermeture.
- Mise à jour : si l'installation échoue, Fily s'ouvre quand même. La même version n'est retentée que le lendemain.
- CSV : une ligne plus longue que l'en-tête garde toutes ses valeurs, le séparateur est mieux reconnu, et un très long texte ne bloque plus la conversion.
- Classeurs Excel : la copie temporaire est effacée dès la fin, et un caractère invisible ne fait plus échouer la conversion.
- ODS : le commentaire d'une cellule ne se mélange plus à sa valeur.
- Word : un titre numéroté reste un titre, une liste numérotée garde ses numéros, et une cellule fusionnée n'est plus répétée.
- Photos : le profil de couleurs et la date de prise de vue sont gardés, la date aussi pour les photos RAW (jamais la position GPS). Les photos de 200 mégapixels sont acceptées.
- Messages d'erreur : un disque plein, un fichier trop gros pour la mémoire ou une image trop grande pour le format choisi sont dits clairement. Les détails d'un échec sont notés dans un journal, sur votre PC.
- Quitter arrête aussi un export Unreal en cours.
- Mises à jour : Fily s'ouvre tout de suite. La nouvelle version se télécharge pendant que vous l'utilisez et s'installe au lancement suivant.

## [1.3.1] - 2026-12-23

### Corrigé
- Tout télécharger et Tout enregistrer (.zip) : le bouton affiche « Préparation du .zip… » dès le clic et reste bloqué jusqu'au début de l'enregistrement. Rien ne s'affichait, et un second clic annulait le premier. Un échec est maintenant signalé.

## [1.3.0] - 2026-12-22

### Modifié
- Vidéos : par défaut, Fily garde l'image d'origine quand le format de sortie l'accepte. La conversion est presque instantanée et sans perte, mais le fichier n'est plus allégé. Pour alléger une vidéo ou la lire sur un vieil appareil, choisissez un codec dans les Paramètres. Un choix déjà enregistré ne change pas.
- Petits PC (4 cœurs logiques au plus) : encodage H.264 par le processeur environ deux fois plus rapide, avec une légère perte de qualité.
- « Garder l'original » : une vidéo H.264 en 10 bits ou 4:4:4, que presque aucun appareil ne lit en MP4 ou MOV, est maintenant réencodée vers ces formats.

## [1.2.1] - 2026-12-22

### Corrigé
- Page Licences : le trait du pied de page ne barre plus le texte des cartes, et le bas de chaque carte est de nouveau aligné.

## [1.2.0] - 2026-12-22

### Ajouté
- Paramètres, Encodage des vidéos : codec (H.264, H.265, AV1, ou garder la vidéo d'origine sans réencodage quand le format l'accepte), quatre niveaux de qualité, et processeur ou carte graphique NVIDIA. Si la carte échoue, le processeur prend le relais. Sans rien changer, MP4, MKV et MOV sont encodés comme avant.

### Modifié
- Télécharger une vidéo : départ plus rapide, l'analyse faite au collage du lien n'est plus refaite au téléchargement. Sur les sites qui découpent leurs vidéos, quatre morceaux sont téléchargés à la fois.
- YouTube plus fiable : Fily embarque Deno, le moteur JavaScript que yt-dlp demande pour trouver tous les formats. L'installeur grossit d'environ 40 Mo.
- Conversion vers WEBM plus rapide : l'encodage VP9 utilise mieux les cœurs du processeur.

## [1.1.0] - 2026-12-21

### Ajouté
- Famille 3D : STL (binaire ou texte), 3MF, OBJ, PLY, GLB et OFF vers STL, 3MF, OBJ, GLB ou PLY. Le STL binaire, sans signature, est reconnu à sa taille.
- Page Formats : un tableau de tous les formats que Fily lit et produit, famille par famille, tiré directement du serveur, et une section 3D.

### Corrigé
- Fenêtres étroites : plus aucune page ne déborde en largeur. La barre du haut se replie par étapes (boutons en icônes, onglet Télécharger raccourci, onglets en icônes), et le tableau des formats passe à la ligne.

## [1.0.0] - 2026-12-20

### Ajouté
- Famille Bureautique : DOC, ODT, RTF, PPTX et ODP vers PDF, ou leurs pages en PNG, JPG ou WEBP, avec un LibreOffice déjà installé (Fily ne le télécharge pas). Sans fenêtre, profil à part, macros coupées ; sans LibreOffice, la ligne dit où le trouver.
- Tableaux en entrée : TSV, XLSM (macros ignorées), anciens classeurs XLS et classeurs OpenDocument ODS, vers CSV, JSON et XLSX.
- Famille E-mails : un .eml ou un .msg d'Outlook devient une page HTML, un PDF ou un texte, avec ses en-têtes et la liste de ses pièces jointes. La page HTML n'exécute rien et ne charge rien d'Internet.
- Images en entrée : SVG, PSD (son image aplatie), JPEG XL et photos RAW (DNG, CR2, CR3, NEF, ARW, développées avec la balance des blancs de l'appareil), reconnus à leur contenu et convertis vers toutes les sorties images.
- PDF en entrée : chaque page en PNG, JPG ou WEBP (un .zip au-delà d'une page), son texte en TXT, ou un Word qui garde le texte et les paragraphes mais pas la mise en page (indiqué sous le nom du fichier). Un PDF protégé par mot de passe ou sans texte (scan) donne un message clair.

### Modifié
- Toutes les pages utilisent la largeur de la fenêtre ; la page Formats range ses familles sur deux colonnes.

## [0.9.0] - 2026-12-20

### Ajouté
- File d'attente : les fichiers passent dans l'ordre où ils ont été lancés, et chaque ligne en attente affiche sa place (« Dans la file, 2e »).
- Bouton « Mettre la file en pause » sur les pages Convertir, Télécharger une vidéo et Unreal : ce qui tourne finit, rien de nouveau ne démarre jusqu'à la reprise.
- Page Identifier : déposez un fichier, Fily dit son vrai format (lu dans son contenu), si son extension est juste et en quoi il peut le convertir.

## [0.8.5] - 2026-12-20

### Corrigé
- La croix arrête vraiment une conversion ou un téléchargement par lien en cours : sa place se libère et les suivants démarrent. Un fichier retiré pendant qu'il attend son tour ou pendant son envoi n'est plus converti.

## [0.8.4] - 2026-12-17

### Sécurité
- Asset Unreal piégé : il ne peut plus faire écraser une image ou un modèle 3D en dehors du dossier de travail de Fily.
- Tableau vers XLSX : un texte qui commence par « = » reste du texte, il ne devient plus une formule.

## [0.8.3] - 2026-12-17

### Sécurité
- Conversion en PDF : un document Markdown ou HTML piégé ne peut plus faire contacter un site ou un partage réseau par Fily.

## [0.8.2] - 2026-12-15

### Modifié
- Lien vers un site qui protège ses fichiers contre la copie (Spotify…) : Fily explique pourquoi il ne peut pas les récupérer, au lieu d'un message vague.

## [0.8.1] - 2026-12-14

### Corrigé
- Après l'écran d'ouverture, la page ne rejoue plus son animation d'arrivée : elle est déjà en place quand l'écran s'efface.

## [0.8.0] - 2026-12-14

### Ajouté
- Écran d'ouverture en plein écran au lancement de Fily : le logo se pose, ses flèches arrivent en sens opposé, puis la page apparaît. Une fois par onglet, passé d'un clic ou d'une touche, absent avec « mouvement réduit ».

## [0.7.7] - 2026-12-14

### Ajouté
- Bouton **Convertir** sur chaque fichier en attente : il le convertit seul, sans passer par « Tout convertir ».

## [0.7.6] - 2026-12-14

### Corrigé
- Word : l'adresse d'un lien n'est plus répétée quand son texte contient du gras ou de l'italique.
- Mise à jour au lancement : l'icône de Fily apparaît près de l'horloge pendant le téléchargement, et un second double-clic ne lance plus un second Fily qui recommençait la mise à jour.

## [0.7.5] - 2026-12-13

### Corrigé
- **Quitter** efface maintenant les fichiers temporaires de Fily tout de suite, comme annoncé dans Paramètres, au lieu d'attendre le lancement suivant.
- Le programme d'installation d'une mise à jour (environ 130 Mo) est effacé une fois Fily à jour.

## [0.7.4] - 2026-12-13

### Corrigé
- Paramètres : le bloc « Ménager le PC » s'affichait écrasé sur une seule ligne (il reprenait le style des jauges de la page Compression).

## [0.7.3] - 2026-12-12

### Modifié
- Interface rangée en un fichier par page (Convertir, Télécharger, Unreal, Paramètres, Compression, FAQ) : rien ne change à l'écran.

## [0.7.2] - 2026-12-11

### Corrigé
- Chaque fichier lancé était envoyé et converti deux fois (un seul résultat gardé) : jusqu'à deux fois moins de calcul, et une vidéo de 8 Go n'est plus envoyée en double.
- « Tout télécharger (.zip) » ne passe plus par la mémoire, ni de Fily ni du navigateur : plusieurs vidéos de plusieurs Go se téléchargent sans ralentir le PC. Les fichiers sont rangés sans être recompressés (ils le sont déjà), ce qui est bien plus rapide.
- Un gros fichier envoyé n'est plus écrit deux fois sur le disque : une vidéo de 8 Go n'occupe plus 16 Go pendant l'envoi, et la conversion démarre aussitôt.
- Les vidéos reçues pour lire leurs pistes sont effacées dès que l'onglet est fermé, au lieu de rester jusqu'à la fermeture de Fily.
- Un tableau avec deux colonnes du même nom ne perd plus la première (« Nom » et « Nom (2) »), et une cellule CSV sur plusieurs lignes garde ses retours à la ligne.
- Un fichier de paramètres modifié à la main avec une valeur invalide n'empêche plus Fily de démarrer.
- Un long document Word ou HTML converti en Markdown ou en texte n'est plus lent : 0,2 s au lieu de 16 s pour un document d'environ 1 Mo.

## [0.7.1] - 2026-12-11

### Ajouté
- Icône de Fily près de l'horloge, comme pour LMAgent : on voit que Fily tourne en tâche de fond, et un clic droit propose **Ouvrir Fily** (aussi au double clic) ou **Quitter Fily**. Le bouton Quitter de la page la retire aussi.

## [0.7.0] - 2026-12-11

### Ajouté
- Bouton **Pistes** sur une vidéo : choix de la piste vidéo, d'une ou plusieurs pistes audio et des sous-titres, gardés en pistes ou incrustés dans l'image. La meilleure qualité vidéo et audio est signalée. Sans choix, Fily garde désormais la langue par défaut du fichier et les sous-titres que le format accepte.
- Page **Quel format choisir ?** (bouton Formats en haut) : pour chaque famille, le format qui compresse le mieux et ce qu'on y perd en échange (qualité, lecture sur les appareils, vitesse, transparence), avec ou sans perte, et les assets Unreal.

### Modifié
- Le badge « Serveur local sur 127.0.0.1 » quitte l'en-tête. Sur les pages FAQ, Formats et Paramètres, aucun onglet de la barre n'est plus mis en avant.
- « Vos fichiers restent ici » passe dans un pied de page, sur toutes les pages, avec le lien vers les licences. Il précise que le téléchargement de vidéos depuis le web demande une connexion.
- Nouveau logo : une page de fichier au coin plié, traversée de deux flèches opposées, à la place du F. Il remplace aussi l'icône de Fily dans Windows (programme, installeur, notifications) et l'onglet du navigateur.

## [0.6.0] - 2026-12-11

### Ajouté
- Documents Word et pages HTML acceptés en entrée, et Markdown et texte brut en sortie : un Word ou une page web devient du Markdown ou du texte (titres, listes, gras, liens et tableaux gardés), et inversement. La FAQ explique pourquoi certaines conversions ne vont que dans un sens.
- Page **FAQ** (point d'interrogation en haut à droite) : les questions qu'on se pose sur Fily, de la confidentialité aux longues conversions. Les réponses se déplient en douceur.
- Fily continue de convertir et de télécharger même si l'onglet est fermé, dès que les fichiers sont envoyés. En rouvrant Fily, la liste revient avec les fichiers prêts, et Windows prévient à la fin d'un long travail. Fermer l'onglet pendant un envoi demande confirmation.
- Notification de Windows à la fin d'une conversion ou d'un téléchargement de plus de 30 secondes, quand Fily tourne en arrière-plan (réglage dans les Paramètres).
- Jauge **Ménager le PC** (Paramètres) : choisissez, en cœurs ou en pourcentage, la part du processeur que les conversions peuvent utiliser (la moitié par défaut). Windows applique un vrai plafond, et Fily passe après les autres programmes et traite un fichier à la fois.
- Sous chaque liste, Fily dit clairement que les fichiers (y compris les vidéos récupérées par lien) sont gardés dans un dossier temporaire de Windows, et montre ce dossier.
- Page **Paramètres** (roue dentée en haut à droite) : la limite de 8 Go par fichier peut être désactivée, avec ses contreparties expliquées (place sur le disque, temps de recompression, pistes perdues). Le choix est gardé sur le PC, même après une mise à jour. La page Convertir rappelle la limite, et un fichier trop gros est refusé avant d'être envoyé.

### Corrigé
- Sur une fenêtre étroite, la barre du haut ne déborde plus : les onglets passent en icônes.
- Après une mise à jour, le navigateur ne garde plus l'ancienne version de l'interface en cache.
- Un fichier retiré de la liste est effacé tout de suite du dossier temporaire, au lieu d'attendre la fermeture de Fily. Les restes d'un Fily fermé brutalement sont effacés au lancement suivant.

## [0.5.1] - 2026-12-11

### Corrigé
- Une image non carrée convertie en ICO gardait seulement son petit côté (48x32 donnait une icône 32x21) : elle est maintenant centrée sur un carré transparent, sans perte de définition.

### Tests
- Toutes les conversions du catalogue sont testées (224 paires, images, audio, vidéo, tableaux, documents) : chaque format d'entrée est fabriqué puis converti vers chaque sortie autorisée, et le résultat est vérifié à son contenu.

## [0.5.0] - 2026-12-11

### Ajouté
- Petites animations, comme LMAgent : lumières de fond qui dérivent lentement, blocs qui entrent en cascade à chaque page, onglet actif qui glisse, chiffres de la session qui défilent, boutons qui se soulèvent au survol, « Terminé » qui ressort et secousse en cas d'erreur. Rien avec le réglage « mouvement réduit » de Windows.
- Vraie page **Licences** (lien « Licences des composants ») : la licence de Fily en tête, les 75 composants par groupe avec version, licence et site du projet, recherche, et texte complet de chaque licence dans une fenêtre.

### Modifié
- Fily est publié sous licence PolyForm Noncommercial 1.0.0 (`LICENSE.md`) : usage, modification et partage libres sans but commercial.

## [0.4.1] - 2026-12-11

### Ajouté
- L'installeur propose de ne pas installer la partie Unreal (environ 50 Mo) ; sans elle, la page Unreal est masquée. Le choix est gardé aux mises à jour.

### Modifié
- README refait : logo, badges, capture d'écran, points forts, les trois pages, installation, confidentialité, crédits et licences.

## [0.4.0] - 2026-12-11

### Ajouté
- Ajout de `CLAUDE.md`, `AGENTS.md` et de ce journal des versions.
- Page « Télécharger une vidéo » (onglet à côté de Convertir) : coller un lien YouTube, TikTok, Instagram, SoundCloud… (yt-dlp), choisir le format (MP4, WebM, MKV, MP3, M4A, WAV, FLAC, OGG), la qualité et les fps réellement disponibles (maximum présélectionné), suivre la récupération de 0 à 100 %, puis enregistrer le fichier ou l'envoyer à la page Convertir.
- Playlists : une ligne par élément (200 au plus), avec un format commun au choix.
- yt-dlp est embarqué à part, vérifié par son empreinte au build, et se met à jour une fois par jour.
- `outils/lancer_interface.bat` lance Fily depuis le code.
- Textures DDS de jeux vidéo (DXT1, DXT3, DXT5, BC4 à BC7, non compressées) reconnues à leur contenu et converties en PNG, JPG, WEBP et les autres formats d'image.
- Assets de jeux Unreal Engine (.uasset, .umap) convertis selon leur contenu, comme FModel : texture en PNG, modèle 3D en GLB, son en WAV, le reste en JSON. Programme `fily-unreal` (C#, CUE4Parse) embarqué ; le .uasset est rangé avec ses .uexp et .ubulk, version d'Unreal et .usmap au choix.
- Dossier `licences/` (installé avec Fily) : licences de ffmpeg, yt-dlp, CUE4Parse, des bibliothèques Python et .NET et de la police Geist, régénéré par `installeur/generer_licences.py`.
- Page **Unreal** : glisser les assets avec leurs .uexp et .ubulk (regroupés tout seuls), version d'Unreal et .usmap du jeu pour toute la page, aperçu des textures, téléchargement ou archive ZIP. Un asset Unreal déposé sur la page Convertir y renvoie.
- Lien discret « Licences des composants » sur la page Convertir.

### Modifié
- Le badge devient « Serveur local sur 127.0.0.1 » et la note de confidentialité précise ce qui contacte Internet.

## [0.3.0] - 2026-12-10

### Ajouté
- Mise à jour automatique au lancement, comme LMAgent : Fily interroge la dernière version GitHub, télécharge le `.msi`, vérifie son SHA-256 puis l'installe en silence et se relance. Hors exe installé, ou en cas d'erreur, Fily démarre normalement.
- Note de confidentialité : seule la recherche de mise à jour contacte GitHub.

## [0.2.0] - 2026-12-10

### Ajouté
- Détection du vrai format par le contenu (signatures binaires, conteneurs RIFF, ISO BMFF, EBML, Ogg, ASF, ZIP, et texte) : l'extension n'est jamais crue.
- Fichiers sans extension : le format est deviné en ouvrant le fichier.
- Garde-fous par famille : le serveur refuse une conversion hors famille (par exemple PNG vers MP3).
- Option « extension corrigée » quand le contenu ne correspond pas à l'extension.
- Famille Documents : Markdown et texte vers HTML+CSS, PDF ou Word.
- Sortie AVIF pour les images.
- Lecture des textes UTF-16 et des CSV avec champs entre guillemets.

### Modifié
- Arborescence comme LMAgent : `src/`, `web/`, une fonction par fichier.

## [0.1.1] - 2026-12-10

### Modifié
- Interface : plus de tirets longs ni de points médians.

## [0.1.0] - 2026-12-10

### Ajouté
- Première version : convertisseur de fichiers 100 % local (images, audio, vidéo, données), interface web sombre, installeur `.msi`.

[1.14.1]: https://github.com/gossotjeanbaptiste/Fily/releases/tag/v1.14.1
[1.14.0]: https://github.com/gossotjeanbaptiste/Fily/releases/tag/v1.14.0
[1.13.0]: https://github.com/gossotjeanbaptiste/Fily/releases/tag/v1.13.0
[1.12.1]: https://github.com/gossotjeanbaptiste/Fily/releases/tag/v1.12.1
[1.12.0]: https://github.com/gossotjeanbaptiste/Fily/releases/tag/v1.12.0
[1.11.2]: https://github.com/gossotjeanbaptiste/Fily/releases/tag/v1.11.2
[1.11.1]: https://github.com/gossotjeanbaptiste/Fily/releases/tag/v1.11.1
[1.11.0]: https://github.com/gossotjeanbaptiste/Fily/releases/tag/v1.11.0
[1.10.1]: https://github.com/gossotjeanbaptiste/Fily/releases/tag/v1.10.1
[1.10.0]: https://github.com/gossotjeanbaptiste/Fily/releases/tag/v1.10.0
[1.9.1]: https://github.com/gossotjeanbaptiste/Fily/releases/tag/v1.9.1
[1.9.0]: https://github.com/gossotjeanbaptiste/Fily/releases/tag/v1.9.0
[1.8.0]: https://github.com/gossotjeanbaptiste/Fily/releases/tag/v1.8.0
[1.7.0]: https://github.com/gossotjeanbaptiste/Fily/releases/tag/v1.7.0
[1.6.0]: https://github.com/gossotjeanbaptiste/Fily/releases/tag/v1.6.0
[1.5.0]: https://github.com/gossotjeanbaptiste/Fily/releases/tag/v1.5.0
[1.4.0]: https://github.com/gossotjeanbaptiste/Fily/releases/tag/v1.4.0
[1.3.1]: https://github.com/gossotjeanbaptiste/Fily/releases/tag/v1.3.1
[1.3.0]: https://github.com/gossotjeanbaptiste/Fily/releases/tag/v1.3.0
[1.2.1]: https://github.com/gossotjeanbaptiste/Fily/releases/tag/v1.2.1
[1.2.0]: https://github.com/gossotjeanbaptiste/Fily/releases/tag/v1.2.0
[1.1.0]: https://github.com/gossotjeanbaptiste/Fily/releases/tag/v1.1.0
[1.0.0]: https://github.com/gossotjeanbaptiste/Fily/releases/tag/v1.0.0
[0.9.0]: https://github.com/gossotjeanbaptiste/Fily/releases/tag/v0.9.0
[0.8.5]: https://github.com/gossotjeanbaptiste/Fily/releases/tag/v0.8.5
[0.8.4]: https://github.com/gossotjeanbaptiste/Fily/releases/tag/v0.8.4
[0.8.3]: https://github.com/gossotjeanbaptiste/Fily/releases/tag/v0.8.3
[0.8.2]: https://github.com/gossotjeanbaptiste/Fily/releases/tag/v0.8.2
[0.8.1]: https://github.com/gossotjeanbaptiste/Fily/releases/tag/v0.8.1
[0.8.0]: https://github.com/gossotjeanbaptiste/Fily/releases/tag/v0.8.0
[0.7.7]: https://github.com/gossotjeanbaptiste/Fily/releases/tag/v0.7.7
[0.7.6]: https://github.com/gossotjeanbaptiste/Fily/releases/tag/v0.7.6
[0.7.5]: https://github.com/gossotjeanbaptiste/Fily/releases/tag/v0.7.5
[0.7.4]: https://github.com/gossotjeanbaptiste/Fily/releases/tag/v0.7.4
[0.7.3]: https://github.com/gossotjeanbaptiste/Fily/releases/tag/v0.7.3
[0.7.2]: https://github.com/gossotjeanbaptiste/Fily/releases/tag/v0.7.2
[0.7.1]: https://github.com/gossotjeanbaptiste/Fily/releases/tag/v0.7.1
[0.7.0]: https://github.com/gossotjeanbaptiste/Fily/releases/tag/v0.7.0
[0.6.0]: https://github.com/gossotjeanbaptiste/Fily/releases/tag/v0.6.0
[0.5.1]: https://github.com/gossotjeanbaptiste/Fily/releases/tag/v0.5.1
[0.5.0]: https://github.com/gossotjeanbaptiste/Fily/releases/tag/v0.5.0
[0.4.1]: https://github.com/gossotjeanbaptiste/Fily/releases/tag/v0.4.1
[0.4.0]: https://github.com/gossotjeanbaptiste/Fily/releases/tag/v0.4.0
[0.3.0]: https://github.com/gossotjeanbaptiste/Fily/releases/tag/v0.3.0
[0.2.0]: https://github.com/gossotjeanbaptiste/Fily/releases/tag/v0.2.0
[0.1.1]: https://github.com/gossotjeanbaptiste/Fily/releases/tag/v0.1.1
[0.1.0]: https://github.com/gossotjeanbaptiste/Fily/releases/tag/v0.1.0
