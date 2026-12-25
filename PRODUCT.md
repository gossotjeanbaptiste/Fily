# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Stack
Python + Flask (backend, conversions). Frontend: the user allowed React or Tailwind; chosen: plain HTML/CSS/JS served by Flask, no build step and no CDN, so the app stays 100 % offline and the installer stays simple. Packaged as a Windows `.msi` (PyInstaller + WiX v5), released from a `vX.Y.Z` tag by GitHub Actions — same recipe as the author's LMAgent project.

## Users
The author first (a student developer on Windows), then anyone who downloads the release. They have a file in the wrong format and want the right one now, without uploading it to an online converter.

## Product Purpose
Fily (pronounced "fy-lee") converts files locally: drop files, pick a target format, download the result. Success = a conversion in a few seconds, zero network traffic, zero setup after installing the `.msi`.

## Positioning
Online converters upload your files to someone else's server. Fily never does: the server runs on 127.0.0.1 and the files never leave the machine.

## Capabilities and Constraints
- Images: PNG, JPG, WEBP, BMP, GIF, TIFF, ICO, DDS game textures as input (DXT1/3/5, BC4 to BC7, uncompressed), and image → PDF (Pillow). Input only: SVG (resvg-py), PSD flattened image (Pillow), JPEG XL (imagecodecs; pillow-jxl-plugin rejected, GPL-3.0), camera RAW DNG/CR2/CR3/NEF/ARW (rawpy + LibRaw, LGPL-2.1, kept as a replaceable DLL).
- Background removal: its own page, "Détourer", which starts on drop and shows a draggable before/after (IS-Net run by OpenCV on the CPU, about 1 s). Transparent, or white for JPG, BMP and PDF. The model (178 MB) is downloaded on first use, SHA-256 checked; its training images (DIS5K) are for non-commercial use.
- PDF pages: its own page, "PDF". Drop PDFs and images, then reorder, rotate, remove or keep pages in one grid; output is one PDF or one per page, optionally with a password (AES-256). A protected PDF is opened with its password, never cracked. Nothing from removed pages stays in the output.
- Hidden info: on the "Identifier" page. Shows location, author, device, dates, software and title of a photo (JPG, PNG, WEBP, HEIC, AVIF) or PDF, and makes a copy without the ticked ones. Photos are never re-encoded: only the metadata segments change. The copy is read back before it is handed over.
- Reading text (OCR): its own page, "Texte". One image or PDF at a time, read by the Windows engine (Windows.Media.Ocr through PowerShell, nothing bundled, languages installed in Windows). The text is corrected next to the page, then saved as TXT, Word or the original PDF with an invisible text layer. Pages that already have text are not read again. No handwriting.
- Subtitles from speech: its own page, "Sous-titres". whisper.cpp on the CPU: "Rapide" (small, 190 MB) or "Précis" (large-v3-turbo, 570 MB), downloaded on first use, SHA-256 checked. The "base" model was rejected: it loops on French. Lines are corrected in the page, then saved as SRT, VTT, TXT or as a selectable track in the video (stream copy). Optional part of the installer, ticked by default; without it the page is hidden. No burnt-in subtitles, no translation.
- Trimming: its own page, "Couper". Keep one passage of one video or sound. Video: exact (re-encoded) or fast (stream copy, starts at the previous keyframe). Sound: always stream copy (FLAC rewritten losslessly). The file plays from disk in the page; formats the browser cannot play show still frames.
- File size reduction: its own page, "Alléger". The user states what a site asks for (maximum weight, accepted formats among JPG, PNG, WEBP, AVIF and PDF, longest side) and Fily keeps the best quality that fits, shrinking dimensions only if allowed. Videos and sounds get the bitrate that fits; PDF and Office files keep their format and text, only their images are recompressed; ASCII STL becomes binary. Animated images and plain text are refused.
- Audio / video: MP3, WAV, FLAC, OGG, M4A, MP4, WEBM, MKV, MOV, AVI; video → audio and video → GIF (ffmpeg, bundled). Music keeps its title, artist and album; its cover art follows to MP3, M4A and FLAC.
- Read-only structured data: YAML (1.2 rules, PyYAML), TOML, XML (stdlib) → JSON with everything kept, or CSV / XLSX when the file holds a list. EPUB → the document outputs, without its images.
- Subtitles: SRT, VTT, ASS (SSA in) through ffmpeg. Archives: ZIP, 7Z (py7zr), TAR, TAR.GZ → ZIP or TAR.GZ, streamed from one to the other (7Z is extracted first); paths leaving the archive are refused.
- Data: CSV ↔ JSON ↔ XLSX (stdlib + openpyxl); also read: TSV, XLSM (macros ignored), XLS (xlrd), ODS (stdlib XML). Workbooks (XLSX, XLSM, XLS, ODS) → PDF through LibreOffice, only offered when it is installed.
- 3D printing: Prusa binary G-code (BGCODE) → GCODE, or its largest preview image as PNG. No mesh output: the file only holds toolpaths.
- 3D models: STL (binary and text), 3MF, OBJ, PLY, GLB, OFF → STL, 3MF, OBJ, GLB, PLY (trimesh + networkx for 3MF). Read from memory only: an OBJ or GLB cannot make Fily read other files on disk.
- Office documents: DOC, ODT, RTF, PPTX, ODP → PDF or page images, and DOC, ODT, RTF → DOCX, only through a LibreOffice already installed (found in the registry, Program Files or PATH; never downloaded). Separate profile per conversion, macros disabled.
- E-mails: EML (stdlib) and Outlook MSG (olefile) → HTML (no script, nothing loaded from the network), PDF, text; attachments listed, not converted.
- Documents: Markdown and plain text → styled HTML page, PDF (xhtml2pdf, no network), Word (python-docx). DOCX → PDF goes through LibreOffice when it is installed, to keep the layout; otherwise the row says the layout is lost.
- PDF as input (pypdfium2): each page as PNG/JPG/WEBP (a .zip past one page), its text, or Word with the text but not the layout (said in the row). PyMuPDF and pdf2docx were rejected: AGPL, incompatible with Fily's licence.
- The real format is always detected from the file content (magic bytes), never trusted from the extension; each family only converts within itself (images also to PDF, PDF to images and text).
- Local only: listens on 127.0.0.1, opens the browser at launch.
- Second page, "Télécharger une vidéo": paste a link (YouTube, TikTok, Instagram, SoundCloud…), pick format, quality and fps among what is really available, then save the file or send it to the Convertir page. A downloaded sound carries its title, artist and cover art (no cover in WAV). Uses the bundled yt-dlp; this page, the update checks and the one-time IS-Net model download are the only network traffic. No accounts or cookies.
- Installer: per-user `.msi`, no admin rights, upgrades replace the previous version.

## Brand Commitments
Name: Fily. Interface language: French.

## Evidence on Hand
No testimonials, users or benchmarks exist; do not invent any.

## Product Principles
1. Nothing leaves the machine — say it, and make it true.
2. One screen, one job: drop, choose, get the file.
3. Show what is possible for the file the user dropped, not a catalogue of every format.
