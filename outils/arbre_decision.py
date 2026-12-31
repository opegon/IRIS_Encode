"""outils/arbre_decision.py — Document PDF de l'arbre de décision d'IRIS Encode.

Outil de documentation, sans dépendance Python. Produit, à la racine du
projet, `IRIS_Encode_arbre_de_decision_v<RELEVE>.pdf` : tous les tests et
décisions appliqués à un fichier vidéo, de l'entrée à la sortie, en pièces
A4 (un diagramme Mermaid par page, mis à l'échelle de la page).

    python outils/arbre_decision.py            # PDF à la racine du projet
    python outils/arbre_decision.py --html     # garde aussi le HTML à côté
    python outils/arbre_decision.py --a3       # vue d'ensemble condensée, une page A3 paysage

Il faut un Microsoft Edge ou un Google Chrome récent (impression sans
interface ; la variable IRIS_NAVIGATEUR en impose un) et l'accès réseau :
Mermaid est chargé depuis cdn.jsdelivr.net.

**Le contenu est écrit à la main**, d'après le code de la version `RELEVE`.
Il ne se met pas à jour seul : quand la logique de décision change, revoir les
pièces contre le code (`core/decision.py`, `core/encoder.py`,
`core/scanner.py`, `core/preflight.py`, `tui/screens/run.py`), puis relever
`RELEVE`. L'outil avertit quand `RELEVE` et `version.py` diffèrent.

Déroulé : la page est servie par un serveur local éphémère. Elle porte une
image `/attendre` que le serveur ne rend qu'une fois les diagrammes dessinés
(POST `/pret`) : l'événement `load` attend donc le rendu, et le navigateur
n'imprime qu'après. Imprimée sans cette attente, la page sortait avec des
diagrammes à moitié dessinés.
"""
from __future__ import annotations

import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from datetime import date
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent

# Version du code sur laquelle le contenu des pièces a été relevé et vérifié.
RELEVE = "0.9.3.54"

# Corps minimal accepté pour le texte d'un diagramme, une fois mis à l'échelle.
CORPS_MIN_PT = 7.5
# Pour la vue d'ensemble A3 (--a3), plus dense : 5,4 pt au relevé 0.9.3.27,
# vérifié lisible ; en dessous de 5 pt, condenser les blocs.
CORPS_MIN_A3_PT = 5.0

MOIS = ("janvier", "février", "mars", "avril", "mai", "juin", "juillet",
        "août", "septembre", "octobre", "novembre", "décembre")

PIECES: list[dict] = []


def piece(chap, num, orient, titre, sous_titre, mermaid, notes=(), source=""):
    PIECES.append(dict(chap=chap, num=num, orient=orient, titre=titre,
                       sous_titre=sous_titre, mermaid=mermaid.strip("\n"),
                       notes=list(notes), source=source))


CLASSES = """
  classDef test fill:#FFFFFF,stroke:#051C2C,stroke-width:1.6px,color:#051C2C
  classDef enc fill:#2251FF,stroke:#1A3FCC,color:#FFFFFF
  classDef ok fill:#D3F1FB,stroke:#00A9F4,color:#051C2C
  classDef dv fill:#051C2C,stroke:#051C2C,color:#FFFFFF
  classDef off fill:#EFEFEF,stroke:#9A9A9A,color:#4D4D4D
  classDef err fill:#FBE3E3,stroke:#C8102E,color:#7A0A1C
"""


# ── 1. Vue d'ensemble ─────────────────────────────────────────────────────────
piece("Vue d'ensemble", "1", "land",
      "Un fichier traverse trois phases : préparation, décision, exécution",
      "Trajet complet d'un fichier vidéo, du lancement de l'application au fichier suivant du lot",
      """
flowchart LR
  subgraph PREP["Préparation · chapitres 2 et 3"]
    direction TB
    A(["Lancement"]) --> B["Preflight<br/>outils"]
    B --> C["Accueil<br/>filtre des fichiers"]
    C --> D["Analyse<br/>VideoInfo"]
  end
  subgraph DEC["Décision · chapitres 4 à 7"]
    direction TB
    E["Vidéo<br/>decide_video"] --> F["Audio<br/>decide_audio"]
    F --> G["Sous-titres<br/>decide_subtitles"]
    G --> H["SKIP ⇄ REMUX<br/>ajuster_remux"]
    H --> I["Conteneur<br/>MKV ou MP4"]
    I --> J["Nom de sortie<br/>suffixe -iris"]
  end
  subgraph EXE["Exécution · chapitres 8 à 10"]
    direction TB
    L["Mise en file<br/>noms figés"] --> M["Aiguillage<br/>mux, DV, ffmpeg"]
    M --> N{"Sortie<br/>conforme ?"}
    N -->|oui| P["Nom définitif donné,<br/>puis source supprimée<br/>si c'est choisi"]
    N -->|non| Q["Sortie partielle<br/>effacée"]
  end
  PREP --> DEC
  DEC --> K{"Changement<br/>manuel ?"}
  K -->|oui| DEC
  K -->|non| EXE
  class N,K test
  class Q err
  class P ok
""",
      ["Le profil qui décide est le profil effectif : le preset, au niveau choisi au lancement (basic, standard, high), avec les choix de session (agrandissement, suppression des sources) et, en mode manuel, les options de session.",
       "Toute modification de piste ou de réglage (écran Pistes, Assistant, Aperçu, choix de session) relance toute la phase de décision.",
       "Les pièces suivantes détaillent chaque bloc dans l'ordre d'évaluation du code."],
      "core/decision.py (decide) · tui/screens/run.py (_encoder_suivant)")

# ── 2. Lancement ──────────────────────────────────────────────────────────────
piece("Lancement et outils", "2", "port",
      "Seuls ffmpeg et ffprobe sont bloquants ; chaque outil optionnel absent ferme une branche",
      "Contrôle des outils au démarrage et conséquences sur les décisions ultérieures",
      """
flowchart TD
  S(["main.py"]) --> CFG{"config.toml<br/>lisible ?"}
  CFG -->|non| CFG2["Réglages par défaut<br/>fichier non modifié"]
  CFG -->|oui| T
  CFG2 --> T{"ffmpeg et ffprobe trouvés ?<br/>PATH, puis ./bin"}
  T -->|non| DL["Installation proposée<br/>SHA256 exigé<br/>pose tous ou aucun"]
  DL --> T2{"Présents<br/>après coup ?"}
  T2 -->|non| STOP(["Arrêt :<br/>outils manquants"])
  T2 -->|oui| OPT
  T -->|oui| OPT["Outils optionnels absents :<br/>installation proposée"]
  OPT --> TUI(["Accueil"])
  OPT -.-> XS["Fonctions fermées<br/>voir la liste ci-dessous"]
  class CFG,T,T2 test
  class STOP err
  class XS off
""",
      ["Fonctions fermées par un outil absent — dovi_tool ou mkvmerge : ni STRIP_DV ni ENCODE_DV · mkvmerge : ni mux ni greffe étirée · ffmpeg à libplacebo (outil libplacebo), absent ou refusé par le pilote NVIDIA au sondage du lancement : profil 5 en SKIP, pas d'agrandissement, tone mapping SDR au processeur · seconv : pas d'OCR · ffmpeg DVD : titres de DVD non lus.",
       "Ordre de recherche : PATH système, puis le dossier ./bin de l'installation.",
       "Au lancement, les encodeurs matériels sont aussi sondés (hevc_nvenc en 10 bits, par exemple) : le résultat conditionne la chaîne tout-carte et la sortie HEVC SDR en 10 bits (chapitre 9)."],
      "core/preflight.py · main.py · decision.set_strip_dv_available")

# ── 3. Entrée et analyse ──────────────────────────────────────────────────────
piece("Entrée et analyse", "3.1", "port",
      "Six filtres écartent ce qui n'est pas une source avant toute analyse",
      "Du fichier présent dans le dossier à une source lisible par ffprobe",
      """
flowchart TD
  F(["Fichier du dossier"]) --> EXT{"Extension vidéo<br/>reconnue, ou .iso ?"}
  EXT -->|non| IGN["Non listé"]
  EXT -->|oui| INT{"Intermédiaire<br/>nom.iris_étape ?"}
  INT -->|oui| GR1["Grisé, hors sélection<br/>visible pour suppression"]
  INT -->|non| OUT{"Nom finit par -iris ?<br/>sauf .mux-iris, .join-iris"}
  OUT -->|oui| GR2["Sortie d'IRIS : grisée<br/>hors scan récursif<br/>recochable à la main"]
  OUT -->|non| DISC{"Disque ?<br/>ISO, BDMV, VIDEO_TS"}
  DISC -->|oui| TIT["Titres Blu-ray ou DVD :<br/>chaque titre = une source"]
  DISC -->|non| PROBE
  TIT --> PROBE{"ffprobe lit<br/>le fichier ?"}
  PROBE -->|non| ILL["Illisible<br/>cause affichée"]
  PROBE -->|oui| VS{"Flux vidéo<br/>présent ?"}
  VS -->|non| ILL2["Illisible :<br/>no video stream"]
  VS -->|oui| OKS(["Source à analyser<br/>pièce 3.2"])
  class EXT,INT,OUT,DISC,PROBE,VS test
  class ILL,ILL2 err
  class IGN,GR1,GR2 off
  class OKS ok
""",
      ["Extensions reconnues : mp4, mkv, avi, mov, wmv, flv, webm, m4v, 3gp, ts, m2ts, mts, mpg, mpeg, vob.",
       "Un .iso s'ouvre directement : DVD lu dans l'image, Blu-ray monté en lecture seule sans lettre de lecteur (Windows), puis démonté. La sortie va à côté du .iso ; la recherche récursive les ignore.",
       ".mux-iris et .join-iris restent des entrées : une greffe ou un collage existent pour être encodés ensuite."],
      "core/scanner.py (SUPPORTED_EXTENSIONS, est_intermediaire, deja_produit) · core/iso.py · core/bluray.py · core/dvd.py")

piece("Entrée et analyse", "3.2", "port",
      "Le débit retenu est celui de la vidéo seule, jamais celui du conteneur",
      "Enrichissements du VideoInfo : codec caché, débit, cadence, langues, sous-titres illisibles, en-tête HEVC, HDR",
      """
flowchart TD
  S(["Source lisible"]) --> RAW{"rawvideo à<br/>fourcc nul ?"}
  RAW -->|oui| ANB["1er paquet Annex B<br/>→ HEVC ou H.264 imposé"]
  RAW -->|non| BR
  ANB --> BR["Débit de la VIDÉO seule<br/>1 · bit_rate du flux<br/>2 · tag BPS si ≤ conteneur<br/>3 · conteneur − autres pistes"]
  BR --> CD{"Plus de 60 i/s<br/>déclarées ?"}
  CD -->|oui| CD2["Cadence vérifiée<br/>sur les horodatages"]
  CD -->|non| WV
  CD2 --> WV
  BR --> LG{"m2ts sans langue<br/>sur une piste ?"}
  LG -->|oui| MKJ["Langues lues par<br/>mkvmerge -J"]
  LG -->|non| WV
  MKJ --> WV{"Sous-titre<br/>codec unknown ?"}
  WV -->|en-tête WEBVTT| WV2["WebVTT brut<br/>refait en SRT"]
  WV -->|non| HV
  WV2 --> HV{"HEVC à en-tête<br/>sans VPS/SPS/PPS ?"}
  HV -->|oui| HV2["parametres_hors_entete<br/>→ chapitre 9"]
  HV -->|non| HDR
  HV2 --> HDR(["HDR10 lu dans les SEI<br/>profil Dolby Vision relevé<br/>→ pièce 3.3"])
  class RAW,CD,LG,WV,HV test
  class HDR ok
""",
      ["Débit comparé à la cible sans audio ni sous-titres (9 611 kb/s de conteneur pour 5 364 de vidéo, film avec TrueHD) ; conteneur pris sur la durée de l'image et du son (IE-216).",
       "Un tag BPS qui dépasse le débit du conteneur est périmé (recopié par ffmpeg sans recalcul) et écarté.",
       "Une piste dont le débit reste introuvable ne retire rien : le résultat penche vers le réencodage.",
       "Cadence et langues : deux contrôles indépendants. Un MKV annonçant 200 i/s pour 25 sortait à 1/8 du débit demandé (IE-209).",
       "En-tête HEVC sans paramètres (extradata ≤ 23 octets) : fréquent sur les WEB-DL issus de hev1, les paramètres n'étant que dans le flux. Recopié tel quel en MP4 hvc1, il donnait un fichier illisible (IE-205)."],
      "core/scanner.py (_video_bitrate, :925 _cadence_mesuree, _codec_annexe_b, _completer_langues, _reconnaitre_webvtt_brut, _hdr10_metadata, :1211 parametres_hors_entete)")

piece("Entrée et analyse", "3.3", "port",
      "Les sources SD sont mesurées : proportion d'image et entrelacement",
      "Estimation du SAR des DVD convertis, puis analyse de l'entrelacement",
      """
flowchart TD
  S(["VideoInfo<br/>pièce 3.2"]) --> SAR{"720/704 × 480/576<br/>sans SAR ou SAR 1:1<br/>hors titre de disque ?"}
  SAR -->|oui| M1{"SAR dans les<br/>métadonnées ?"}
  M1 -->|oui| MOK["Pas de doute"]
  M1 -->|non| M2["Format d'origine du film<br/>Wikidata P2061<br/>puis image utile, cropdetect"]
  M2 --> M3{"Une seule hypothèse à 5 %<br/>du format du film<br/>ou d'un format standard ?"}
  M3 -->|oui| M4["4:3 ou 16:9 probable<br/>→ sar_impose"]
  M3 -->|non| M5["Indéterminée<br/>4:3 par défaut"]
  SAR -->|non| ENT
  MOK --> ENT
  M4 --> ENT
  M5 --> ENT{"≤ 576 lignes à 25 ou 29,97 i/s<br/>ou déclaré entrelacé ?"}
  ENT -->|non| VI
  ENT -->|oui| I1{"idet : images en<br/>peigne sous 10 % ?"}
  I1 -->|oui| PR["PROGRESSIF"]
  I1 -->|non| I2{"Après fieldmatch :<br/>peigne ≤ 15 % ?"}
  I2 -->|oui| TC["TELECINE"]
  I2 -->|non| EN["ENTRELACE"]
  PR & TC & EN --> VI(["VideoInfo prêt"])
  class SAR,M1,M3,ENT,I1,I2 test
  class VI ok
""",
      ["Tant que l'utilisateur n'a pas confirmé le SAR estimé (touche P, annexe A), l'accueil signale la source par ⚠.",
       "L'analyse d'entrelacement tourne en arrière-plan, 6 passages de 10 s, et reste en cache dans data/analyses.json ; les écrans qui en ont besoin l'attendent.",
       "Une source qui se déclare progressive mais mesurée entrelacée reçoit tout de même un filtre (chapitre 9)."],
      "core/scanner.py (_estimer_sar, analyser_entrelacement) · core/sar.py · core/entrelacement.py · core/analyses.py")

# ── 4. Décision vidéo ─────────────────────────────────────────────────────────
piece("Décision vidéo", "4.1", "port",
      "La super-résolution ne s'applique qu'aux sources SD non HDR, sans repli sur une interpolation",
      "Premier temps de decide_video : agrandissement demandé, source SD, palier atteint, refus",
      """
flowchart TD
  S(["decide_video"]) --> UP{"Agrandissement demandé ?<br/>session Ctrl+U<br/>ou par fichier, Aperçu U"}
  UP -->|non| CL(["Décision classique<br/>pièce 4.2"])
  UP -->|oui| SD{"Source SD ?<br/>hors 4K, petit côté ≤ 576<br/>grand côté ≤ 1 024"}
  SD -->|non| CL
  SD -->|oui| PAL{"palier_cible<br/>largeur affichée"}
  PAL -->|touche le cadre 1080p| CL
  PAL -->|facteur sous 1,2<br/>ou au-delà de 2,7| CLN(["Classique<br/>définition d'origine"])
  PAL -->|agrandir| REF{"Refus ?<br/>source HDR · pas de libplacebo<br/>pilote refusé à l'outil<br/>shader absent · Vulkan KO"}
  REF -->|oui| CLR(["Classique + raison<br/>pas d'agrandissement"])
  REF -->|non| UPS(["1080p : HEVC à 2 500k<br/>bitrate_upscale_sd_kbps<br/>480p, 720p : H.264 au palier<br/>1 ou 2 passes"])
  class UP,SD,PAL,REF test
  class UPS enc
""",
      ["L'agrandissement est un choix de session, désactivé au lancement (Ctrl+U à l'accueil) ; l'Aperçu le règle par fichier.",
       "Une 720p n'est jamais agrandie, même recadrée en scope (1280×536) : encodée, elle ne fait pas mieux que la 720p laissée au lecteur (mesuré, docs/conception-debits.md § 8). Une SD agrandie vise 2 500k, qui garde presque tout l'apport de la super-résolution.",
       "Les facteurs 1,2 (zone morte) et 2,7 (plafond) se règlent dans la section [decision] de config.toml."],
      "core/decision.py:1152 decide_video · :1119 _refus_agrandissement · SEUIL_AGRANDISSEMENT_SD(_LARGEUR) · core/super_resolution.py · core/dovi.py refus_pilote")

piece("Décision vidéo", "4.2", "port",
      "Le cadre de sortie et le sort du Dolby Vision sont fixés avant d'examiner les cas",
      "Début de la décision classique : cadre, tranche de débit, action de base, Dolby Vision",
      """
flowchart TD
  S(["Décision classique"]) --> LIM{"Cadre et tranche<br/>_resolve_limits"}
  LIM -->|4K + keep_4k| L1["Natif · tranche 2160"]
  LIM -->|4K| L2["1920×1080 · tranche 1080"]
  LIM -->|presque 1080p| L3["Natif · tranche 1080"]
  LIM -->|reste| L4["1280×720 · tranche 720"]
  L1 & L2 & L3 & L4 --> DV{"Dolby Vision ?"}
  DV -->|non| DVN["dv_action NONE"]
  DV -->|oui| DVA["Profil : dv, hdr10 ou sdr<br/>presets livrés : hdr10<br/>clé absente : sdr"]
  DVN & DVA --> P5{"Profil 5 vers HDR10/SDR<br/>sans libplacebo, ou outil<br/>refusé par le pilote ?"}
  P5 -->|oui| SK1(["SKIP<br/>outil libplacebo manquant<br/>ou pilote trop ancien"])
  P5 -->|non| ACT["Action de base<br/>tranche sous 1080 et non HDR → H.264<br/>sinon HEVC"]
  ACT --> KDV{"dv_action DV<br/>et HEVC ?"}
  KDV -->|non| NEXT(["Cas 1 à 3<br/>pièce 4.3"])
  KDV -->|oui| RDV{"peut_reencoder_en_dv ?<br/>base HDR10 (8.1 ou 7)<br/>même définition<br/>dovi_tool + mkvmerge"}
  RDV -->|oui| EDV["ENCODE_DV<br/>RPU extrait puis réinjecté"]
  RDV -->|non| CPY["Vidéo recopiée<br/>débit et cadre sans effet"]
  EDV --> NEXT
  CPY --> NEXT
  class LIM,DV,P5,KDV,RDV test
  class ACT enc
  class EDV,CPY,DVA dv
  class SK1 off
""",
      ["Une source est 4K dès que son grand côté atteint 3 200 px ou son petit côté 1 700 px (un scope 3832×1600 compris).",
       "Une source verticale est jugée sur son grand et son petit côté ; le cadre se pose dans son orientation.",
       "Aucune sortie HDR n'est confiée à H.264 : la décision automatique garde une source HDR en HEVC."],
      "core/decision.py:1217 _decide_video_classique · :1228-1256 profil 5 · :1007 _resolve_limits · :1137 _decide_dv · :128 peut_reencoder_en_dv")

piece("Décision vidéo", "4.3", "port",
      "Le premier cas qui répond l'emporte ; le SKIP n'intervient qu'en dernier",
      "Fin de la décision classique : cas 1 à 3, retrait du RPU, SKIP",
      """
flowchart TD
  S(["Action et cadre<br/>pièce 4.2"]) --> C1B{"CAS 1 bis<br/>débit inconnu ?"}
  C1B -->|oui| R1B(["Réencodage<br/>au débit cible"])
  C1B -->|non| C1T{"CAS 1 ter<br/>profil convert_h264<br/>H.264 ≥ h264_min_kbps<br/>sortie HEVC ?"}
  C1T -->|oui| R1T(["HEVC à min(palier ;<br/>max(0,70 s ; min(0,85 s ;<br/>4 250k)))"])
  C1T -->|non| C1{"CAS 1<br/>débit au-dessus de<br/>la cible + 10 % ?"}
  C1 -->|oui| R1(["Réencodage<br/>au débit cible"])
  C1 -->|non| C2{"CAS 2<br/>au-delà du cadre ?"}
  C2 -->|oui| R2(["Réduction · 4K → 1080p :<br/>min(palier ; max(2 000k ;<br/>0,85 × source))<br/>autres : débit source"])
  C2 -->|non| C3{"CAS 3<br/>codec ni h264 ni hevc ?"}
  C3 -->|oui| R3(["Réencodage<br/>débit source gardé"])
  C3 -->|non| ST{"dv_action HDR10<br/>RPU retirable (8.1 ou 7)<br/>dovi_tool + mkvmerge ?"}
  ST -->|oui| RST(["STRIP_DV<br/>RPU retiré, image intacte"])
  ST -->|non| SKIP(["SKIP<br/>débit, définition<br/>et codec conviennent"])
  class C1B,C1,C1T,C2,C3,ST test
  class R1B,R1,R1T,R2,R3 enc
  class RST dv
  class SKIP off
""",
      ["La tolérance de 10 % ne joue que vers le haut : une source sous la cible n'est jamais réencodée pour son débit.",
       "Le cas 1 ter passe avant le cas 1 : la règle H.264 est continue de part et d'autre du palier. Plancher h264_min_kbps : 3 000k par défaut ; dessous, un H.264 au-dessus du palier + 10 % reste au cas 1.",
       "Rapports et plancher mesurés (docs/conception-debits.md § 7 et § 9) : 0,85 est le plus bas rapport sans défaut visible sur aucune planche.",
       "Le cas 3 vaut quelle que soit la définition : VP9, AV1, VC-1, MPEG-2 ou DivX sont réencodés.",
       "Les cas 1 à 3 l'emportent sur le retrait du RPU : un réencodage le supprime déjà. Un SKIP peut encore devenir REMUX au chapitre 6."],
      "core/decision.py:1297-1401 · :920 cible_conversion_h264 · :953 cible_reduction_4k · TOLERANCE_DEBIT_PCT · CODECS_LISIBLES")

# ── 5. Audio ──────────────────────────────────────────────────────────────────
piece("Décision audio", "5.1", "port",
      "Une piste audio est gardée si elle est l'originale, de langue voulue ou de langue inconnue",
      "Sélection des pistes audio de la source, dans l'ordre d'évaluation",
      """
flowchart TD
  P(["Piste audio"]) --> U{"Codec unknown ?<br/>sans décodeur"}
  U -->|oui| EX1(["Exclue,<br/>même cochée"])
  U -->|non| MAN{"Sélection<br/>manuelle ?"}
  MAN -->|oui| M2{"Cochée ?"}
  M2 -->|oui| KEEP
  M2 -->|non| EX2(["Exclue"])
  MAN -->|non| CPY{"copier_pistes ?"}
  CPY -->|oui| KEEP
  CPY -->|non| PAIR{"Paire HD + cœur<br/>même PID ?"}
  PAIR -->|HD sans<br/>preserve_hd_audio| EX3(["Exclue<br/>au profit du cœur"])
  PAIR -->|cœur avec<br/>preserve_hd_audio| EX4(["Exclue<br/>la HD la porte"])
  PAIR -->|sinon| ORI{"Piste originale ?<br/>index 0 ou son cœur"}
  ORI -->|oui| KEEP
  ORI -->|non| LNG{"Langue<br/>déclarée ?"}
  LNG -->|non| KEEP
  LNG -->|oui| LW{"Dans<br/>audio_languages ?"}
  LW -->|oui| KEEP(["Retenue<br/>pièce 5.2"])
  LW -->|non| EX5(["Exclue<br/>langue non voulue"])
  class U,MAN,M2,CPY,PAIR,ORI,LNG,LW test
  class KEEP ok
  class EX1,EX2,EX3,EX4,EX5 off
""",
      ["Une TrueHD et son cœur AC-3 de Blu-ray apparaissent en deux pistes de même PID ; la règle automatique n'en garde qu'une.",
       "Les codes « fre » et « fra » désignent la même langue (normalize_language).",
       "Si la piste 0 est illisible, le rôle de piste originale passe à la première piste lisible.",
       "copier_pistes (Video Basic) garde toutes les pistes lisibles, toutes langues, sans regrouper HD et cœur."],
      "core/decision.py:1540 decide_audio · :1780 _paires_coeur")

piece("Décision audio", "5.2", "port",
      "Les pistes compatibles sont recopiées ; les autres sont transcodées selon leurs canaux",
      "Recopie ou transcodage d'une piste retenue — même règle pour une piste greffée",
      """
flowchart TD
  K(["Piste retenue"]) --> CPA{"copier_pistes ?"}
  CPA -->|oui| CPB{"Déjà en AAC ?"}
  CPB -->|oui| CP0(["COPY"])
  CPB -->|non| A0(["AAC, canaux gardés<br/>au forfait, sans dépasser<br/>le débit source"])
  CPA -->|non| LL{"Sans perte ?<br/>TrueHD, MLP, DTS-HD MA,<br/>FLAC, PCM"}
  LL -->|oui| PH{"preserve_hd_audio ?"}
  PH -->|oui| CP1(["COPY"])
  PH -->|non| TR
  LL -->|non| CC{"AAC, AC3 ou E-AC3<br/>et audio_copy_compatible ?"}
  CC -->|oui| CP2(["COPY"])
  CC -->|non| TR{"audio_hd_codec ac3/eac3<br/>source TrueHD ou DTS<br/>débit lisible ?"}
  TR -->|oui| HD(["Au débit source<br/>plafond AC3 640k<br/>E-AC3 1 024k"])
  TR -->|non| CH{"Canaux ?"}
  CH -->|1| A1(["AAC 64k"])
  CH -->|2| A2(["AAC<br/>audio_stereo_kbps"])
  CH -->|3 à 6| A6(["AC3 ou E-AC3<br/>audio_surround_kbps"])
  CH -->|7 et +| A8(["AC3 ou E-AC3<br/>surround_7_1_kbps<br/>replié en 5.1"])
  class CPA,CPB,LL,PH,CC,TR,CH test
  class A0,HD,A1,A2,A6,A8 enc
  class CP0,CP1,CP2 ok
""",
      ["copier_pistes (Video Basic) : 64k en mono, audio_stereo_kbps, audio_surround_kbps jusqu'à 6 canaux, audio_surround_7_1_kbps au-delà ; débit source inconnu, le forfait seul (IE-229).",
       "Hors copier_pistes, le multicanal sort en E-AC3 quand le profil fixe audio_hd_codec = eac3, en AC3 sinon.",
       "Une piste transcodée voit son titre corrigé (codec, disposition, mention Atmos retirée) ; une piste recopiée n'est jamais retitrée."],
      "core/decision.py:1700 decide_codec_audio · :1512 _transcode_spec · :1624 _aac_spec · :1751 audio_greffee")

piece("Décision audio", "5.3", "port",
      "Une piste qui ne sort pas en AAC est précédée d'un AAC stéréo, lu par défaut",
      "Piste AAC de secours (audio_aac_fallback), posée sur les pistes retenues après 5.2",
      """
flowchart TD
  G(["Piste retenue<br/>et sa décision 5.2"]) --> K{"audio_aac_fallback<br/>sans copier_pistes ?"}
  K -->|non| N1(["Pas de secours<br/>drapeaux de la source"])
  K -->|oui| C{"Sort en AAC ?<br/>recopiée ou transcodée"}
  C -->|oui| N2(["Pas de secours"])
  C -->|non| L{"Une piste retenue<br/>de même langue<br/>sort en AAC ?"}
  L -->|oui| N2
  L -->|non| S(["AAC stéréo écrit<br/>avant la piste<br/>audio_stereo_kbps<br/>64k si mono"])
  S --> D(["Drapeau par défaut<br/>sur la première<br/>piste écrite seule"])
  class K,C,L test
  class S enc
  class D ok
  class N1,N2 off
""",
      ["Ordre écrit, exemple : AAC fre (par défaut), E-AC3 fre, AAC eng, E-AC3 eng. Le client web de Jellyfin sous Chrome ne lit pas l'E-AC3 et ne choisit pas seul une autre piste.",
       "Le secours lit la même piste source ; son titre est corrigé (« FR E-AC3 5.1 Atmos » → « FR AAC 2.0 »).",
       "Une piste audio externe marquée par défaut garde la priorité. Les pistes greffées ne reçoivent pas de secours.",
       "Clé absente d'un profil : pas de secours. Les profils livrés l'activent.",
       "Chaque piste audio garde son nom ; sans nom, elle en reçoit un d'après sa langue, son format et ses canaux. Un sous-titre sans nom reçoit sa langue (IE-230)."],
      "core/decision.py:1665 _poser_secours_aac · :1643 sorties_audio · core/encoder.py:815 drapeaux_secours")

# ── 6. Sous-titres, remux, conteneur ──────────────────────────────────────────
piece("Sous-titres, remux et conteneur", "6.1", "port",
      "Les sous-titres image doublés sont écartés, les autres convertis en texte quand c'est possible",
      "Sélection des sous-titres, puis conversion par OCR ou depuis l'ASS",
      """
flowchart TD
  S(["Sous-titres"]) --> MAN{"Sélection<br/>manuelle ?"}
  MAN -->|oui| KEEP
  MAN -->|non| TT{"Télétexte ?"}
  TT -->|oui| X1(["Écarté<br/>non transportable"])
  TT -->|non| CPS{"copier_pistes ?"}
  CPS -->|oui| KEEP2
  CPS -->|non| LG{"subtitle_languages<br/>défini ?"}
  LG -->|oui| LG2{"Langue inconnue<br/>ou voulue ?"}
  LG2 -->|non| X2(["Écarté"])
  LG2 -->|oui| DBL
  LG -->|non| DBL{"Image doublée par un texte<br/>même langue, même nature ?"}
  DBL -->|oui| X3(["PGS écarté"])
  DBL -->|non| KEEP["Retenu"]
  KEEP --> OCR{"PGS ou VobSub fr/en<br/>seconv présent, hors disque,<br/>DV et copier_pistes ?"}
  OCR -->|oui| OCR2(["SRT par OCR<br/>repli : PGS gardé"])
  OCR -->|non| ASS{"ASS/SSA et ass_to_srt<br/>hors panneaux, chansons,<br/>disque, DV, copier_pistes ?"}
  ASS -->|oui| ASS2(["SRT converti, suivi de l'ASS<br/>si ass_keep_original<br/>repli : ASS gardé"])
  ASS -->|non| KEEP2(["Gardé tel quel"])
  class MAN,TT,CPS,LG,LG2,DBL,OCR,ASS test
  class OCR2,ASS2,KEEP2 ok
  class X1,X2,X3 off
""",
      ["Nature : un SRT forcé ne double qu'un PGS forcé, un SRT complet qu'un PGS complet. Sans langue déclarée, un PGS n'est jamais dit doublé.",
       "« Hors DV » : ni STRIP_DV ni ENCODE_DV, chemins qui écrivent la sortie sans build_command.",
       "copier_pistes garde tous les sous-titres transportables, PGS doublés compris, sans aucune conversion.",
       "ass_keep_original (Series et Series 4K) : le SRT prend la langue, le nom et les drapeaux de la piste ; l'ASS qui le suit perd « défaut » et garde ses polices."],
      "core/decision.py:2140 decide_subtitles · :2200 _pgs_doubles · :2173 ocr_prevu · :2186 ass_converti · core/ocr.py · core/ass.py")

piece("Sous-titres, remux et conteneur", "6.2", "port",
      "Un SKIP devient REMUX dès qu'une piste ferait transcoder la chaîne de lecture",
      "Ajustement SKIP ⇄ REMUX après les décisions audio et sous-titres",
      """
flowchart TD
  V(["Action vidéo"]) --> SR{"SKIP ou<br/>REMUX ?"}
  SR -->|non| END(["Inchangée"])
  SR -->|oui| TD{"Titre de disque<br/>Dolby Vision ?"}
  TD -->|oui| NOM["Aucun motif"]
  TD -->|non| MOT["Motifs de remux :<br/>audio retenu à transcoder<br/>secours AAC à ajouter<br/>PGS doublé laissé de côté<br/>PGS ou VobSub à l'OCR<br/>ASS converti · SAR imposé"]
  MOT --> M1{"Au moins<br/>un motif ?"}
  NOM --> M1
  M1 -->|oui, SKIP| RX(["REMUX<br/>vidéo recopiée<br/>suffixe .remux-iris"])
  M1 -->|non, REMUX| RD(["Décision vidéo<br/>refaite"])
  M1 -->|sinon| END
  class SR,TD,M1 test
  class RX ok
  class END off
""",
      ["Une piste écartée pour sa langue ne déclenche rien : le lecteur ne la choisit pas.",
       "Rappelé par chaque écran qui change les pistes (Pistes, Assistant, Aperçu)."],
      "core/decision.py:2244 motifs_remux · :2273 ajuster_remux")

piece("Sous-titres, remux et conteneur", "6.3", "port",
      "Le MP4 est retenu quand tout y tient ; il cède au MKV plutôt que de perdre une piste",
      "Choix du conteneur de sortie (needs_mkv)",
      """
flowchart TD
  S(["Pistes finales"]) --> CT{"container = mkv ?"}
  CT -->|oui| MKV(["MKV"])
  CT -->|non| D7{"STRIP_DV<br/>d'un profil 7 ?"}
  D7 -->|oui| MKV
  D7 -->|non| AU{"Audio sans perte recopié<br/>ou greffe MKV seulement ?"}
  AU -->|oui| MKV
  AU -->|non| M4{"container = mp4 ?"}
  M4 -->|oui| M4B{"Sous-titres hors MP4<br/>tous doublés<br/>par un texte ?"}
  M4B -->|oui| M4C["Ils sont écartés"]
  M4B -->|non| IMG
  M4C --> IMG
  M4 -->|non, auto| IMG{"Reste un sous-titre<br/>image ou ASS/SSA ?"}
  IMG -->|oui| MKV
  IMG -->|non| MP4(["MP4<br/>HEVC en hvc1<br/>SRT en mov_text"])
  class CT,D7,AU,M4,M4B,IMG test
  class MKV,MP4 ok
""",
      ["Un mux sans réencodage (SKIP + pistes greffées) sort toujours en .mux-iris.mkv, seul format de mkvmerge.",
       "En sortie MKV, un mov_text de la source est converti en SRT : le muxeur Matroska de ffmpeg le refuse.",
       "Une greffe sans perte n'est recopiée, donc n'impose le MKV, qu'avec preserve_hd_audio, et jamais sous copier_pistes, qui la convertit en AAC."],
      "core/decision.py:646 needs_mkv · :616 sous_titres_ecartes · :596 _mkv_impose_par_l_audio")

# ── 7. Nommage ────────────────────────────────────────────────────────────────
piece("Nom de sortie", "7.1", "port",
      "Le nom de sortie retire d'abord ce que la source annonçait et que la sortie n'aura plus",
      "Premières réécritures du nom : marque précédente, groupe de release, définition, codec",
      """
flowchart TD
  N(["Nom de la source"]) --> A["Ancienne marque -iris<br/>et compteur (n) retirés"]
  A --> B{"Dernier terme après tiret<br/>= groupe de release ?"}
  B -->|oui| B2["Groupe retiré"]
  B -->|non| C
  B2 --> C{"Définition<br/>abaissée ?"}
  C -->|oui| C2["2160p, 4K, UHD → 1080p"]
  C -->|non| D
  C2 --> D{"Réencodage HEVC, H264, AV1<br/>sans vidéo recopiée ?"}
  D -->|oui| D2["Marques x264, x265,<br/>HEVC, AV1 retirées"]
  D -->|non| NX
  D2 --> NX(["Suite<br/>pièce 7.2"])
  class B,C,D test
  class NX ok
""",
      ["Groupe de release : un mot seul, qui n'est pas une marque, derrière un nom qui porte au moins une marque de release (définition, codec, HDR, audio, source).",
       "Les marques sont prises comme mots entiers : le 4K de H4K et le 2160 de 3840x2160 ne sont pas touchés.",
       "keep_4k et la vidéo recopiée laissent la marque de définition en place : la définition ne baisse pas."],
      "core/scanner.py (stem_sans_suffixe_produit, stem_sans_groupe, stem_resolution_ramenee, stem_sans_marque_codec)")

piece("Nom de sortie", "7.2", "port",
      "Le nom de sortie dit ce que contient le fichier produit, jamais ce qu'annonçait la source",
      "Dernières réécritures : HDR, audio, agrandissement, puis suffixe et numérotation",
      """
flowchart TD
  S(["Nom réécrit<br/>pièce 7.1"]) --> E{"dv_action ?"}
  E -->|HDR10| E1["DV, DoVi, HDR → HDR10"]
  E -->|SDR| E2["Marques HDR retirées<br/>10bit si sortie 8 bits"]
  E -->|DV ou aucun| F
  E1 --> F
  E2 --> F{"Audio<br/>transcodé ?"}
  F -->|oui| F2["TrueHD, DTS → AC3, E-AC3, AAC<br/>7.1 → 5.1 si replié<br/>Atmos retiré"]
  F -->|non| G
  F2 --> G{"Super-<br/>résolution ?"}
  G -->|oui| G2["Définition du palier atteint<br/>+ upscaled : 480p → 1080p.upscaled"]
  G -->|non| H
  G2 --> H["Suffixe sans redite :<br/>.hevc-iris .h264-iris .av1-iris<br/>.dv-iris .hdr10-iris .remux-iris"]
  H --> J{"Collision ?<br/>source, disque, lot, ou<br/>écriture par un autre IRIS"}
  J -->|oui| J2["Numérotation<br/>nom.hevc-iris(2)"]
  J -->|non| K(["Nom figé<br/>à la mise en file"])
  J2 --> K
  class E,F,G,J test
  class K ok
""",
      ["Exemple : Film.2160p.DV.HDR10.x265.TrueHD.7.1-GROUP devient Film.1080p.HDR10.E-AC3.5.1.hevc-iris.",
       "Pendant l'écriture, la sortie s'appelle nom.iris_encours.mp4 (ou .mkv) ; elle prend le nom figé après les contrôles (pièce 10). Le reste d'une session coupée garde ce nom provisoire : le réessai le remplace, sans numéroter (IE-232).",
       "Un fichier apparu entre-temps sous le nom figé n'est pas écrasé : la sortie est numérotée au renommage."],
      "core/decision.py:723 _stem_a_jour · :434 suffixe_sans_redite · :1803 resoudre_sorties · :1844 nom_libre · :1859 fichier_encours · core/scanner.py (stem_*)")

# ── 8. Exécution ──────────────────────────────────────────────────────────────
piece("Exécution", "8.1", "port",
      "L'exécution aiguille chaque fichier vers mkvmerge, les chemins Dolby Vision ou ffmpeg",
      "Premier temps de _encoder_suivant : aiguillage selon l'action et la nature de la source",
      """
flowchart TD
  Q(["Fichier suivant"]) --> SK{"SKIP sans<br/>piste greffée ?"}
  SK -->|oui| SKD(["Ignoré"])
  SK -->|non| MX{"SKIP + greffes<br/>hors titre de disque ?"}
  MX -->|oui| MUX(["Mux mkvmerge<br/>.mux-iris.mkv"])
  MX -->|non| TI{"Titre de disque<br/>à extraire ?"}
  TI -->|oui| TDV{"STRIP_DV ou<br/>ENCODE_DV ?"}
  TDV -->|oui| TERR(["Erreur<br/>DV d'un clip seul"])
  TDV -->|non| TEX{"Extraction MKV<br/>réussie ?"}
  TEX -->|non| FAIL1(["Échec"])
  TEX -->|oui| SDV
  TI -->|non| SDV{"STRIP_DV ?"}
  SDV -->|oui| STRIP(["Retrait du RPU<br/>pièce 8.4"])
  SDV -->|non| EDV{"ENCODE_DV ?"}
  EDV -->|oui| EDV2(["Réencodage DV<br/>pièce 8.4"])
  EDV -->|non| FF(["Chemin ffmpeg<br/>pièce 8.2"])
  class SK,MX,TI,TDV,TEX,SDV,EDV test
  class MUX ok
  class STRIP,EDV2 dv
  class TERR,FAIL1 err
  class SKD off
  class FF enc
""",
      ["Avant le lot, les sorties qui iraient dans un dossier en lecture seule sont signalées (sorties_bloquees), et les noms figés (resoudre_sorties).",
       "Une exception imprévue met le fichier en échec, libère ses intermédiaires et laisse le lot continuer."],
      "tui/screens/run.py:673 _encoder_suivant · :67 _a_muxer · :2131 _remux_titre · :2202 _extraire_dvd")

piece("Exécution", "8.2", "port",
      "Avant ffmpeg, quatre préparations contournent des défauts mesurés des outils",
      "Chemin ffmpeg, premier temps : mux préalable, passe audio, porteur, sous-titres refaits",
      """
flowchart TD
  S(["Chemin ffmpeg"]) --> PM{"Greffe<br/>étirée ?"}
  PM -->|oui| PM2{"Mux préalable<br/>mkvmerge réussi ?"}
  PM2 -->|non| F1(["Échec"])
  PM2 -->|oui| AP
  PM -->|non| AP{"Audio sans perte transcodé<br/>+ sous-titre tardif ?"}
  AP -->|oui| AP2["Passe audio séparée"]
  AP -->|non| PO
  AP2 --> PO{"MP4 et texte à silence<br/>de plus de 1 800 s<br/>ou WebVTT brut ?"}
  PO -->|oui| PO2["Porteur Matroska"]
  PO -->|non| RF
  PO2 --> RF["Sous-titres refaits<br/>WebVTT → SRT, OCR, ASS → SRT<br/>(+ ASS d'origine derrière)"]
  RF --> SS{"S ou X<br/>pendant l'OCR ?"}
  SS -->|oui| SK(["Arrêté"])
  SS -->|non| BC(["Commande<br/>pièce 8.3"])
  class PM,PM2,AP,PO,SS test
  class AP2,PO2,RF ok
  class BC enc
  class F1 err
  class SK off
""",
      ["Mux préalable : ffmpeg ne sait pas étirer une piste greffée ; mkvmerge la greffe dans un intermédiaire, que ffmpeg encode ensuite.",
       "Passe audio séparée : une même invocation qui décode un audio sans perte et mappe un sous-titre au premier repère tardif perdait la piste, code de retour nul.",
       "Porteur Matroska : le muxeur MP4 de ffmpeg écrase les temps d'un sous-titre texte après un silence de plus de 2³¹ µs."],
      "tui/screens/run.py:748-782 · :2254 _premux · :1013 _audio_prepass · :1104 _porter_sous_titres · :1255 _sous_titres_refaits")

piece("Exécution", "8.3", "port",
      "Une chaîne tout-carte qui bute en cours de fichier est relancée une fois au processeur",
      "Chemin ffmpeg, second temps : commande, lancement, relance hors puce",
      """
flowchart TD
  S(["Préparations faites<br/>pièce 8.2"]) --> BC["Chapitres écrits<br/>build_command · chapitre 9"]
  BC --> VE{"Commande<br/>refusée ?"}
  VE -->|oui| F2(["Erreur"])
  VE -->|non| RUN["ffmpeg lancé, sortie<br/>en nom.iris_encours"]
  RUN --> RC{"Code 0 ?"}
  RC -->|non| HP{"Tout-carte en échec<br/>au raccord, 1re fois ?"}
  HP -->|oui| RUN2["Relance avec filtres<br/>au processeur"]
  RUN2 --> RC
  HP -->|non| CTL(["Contrôle<br/>chapitre 10"])
  RC -->|oui| CTL
  class VE,RC,HP test
  class RUN,RUN2,BC enc
  class F2 err
""",
      ["« Commande refusée » : sortie identique à la source, ou encodeur que le sondage du lancement a déjà refusé (la cause du sondage est affichée au lieu de l'erreur ffmpeg).",
       "Relance hors puce : un fichier fait de deux encodages collés change de paramètres en route ; les filtres sur la carte ne savent pas se reconstruire (« Error reinitializing filters »).",
       "Pas de relance si le fichier a été passé (S) ou le lot arrêté."],
      "tui/screens/run.py:784-861 · core/encoder.py:599 relancer_hors_puce")

piece("Exécution", "8.4", "land",
      "Les chemins Dolby Vision passent par dovi_tool et mkvmerge plutôt que par build_command",
      "Étapes du retrait du RPU (STRIP_DV) et du réencodage préservant le Dolby Vision (ENCODE_DV)",
      """
flowchart TB
  subgraph STR["STRIP_DV · retrait du RPU sans réencodage"]
    direction LR
    S0{"Sortie ?"} -->|MKV| S1["ffmpeg<br/>flux HEVC brut"]
    S1 --> S2["dovi_tool<br/>remove"]
    S2 --> S3["ffmpeg<br/>pistes audio<br/>si transcodé ou secours"]
    S3 --> S4(["mkvmerge<br/>.hdr10-iris.mkv"])
    S0 -->|MP4 sans greffe| S5(["ffmpeg -bsf dovi_rpu strip<br/>.hdr10-iris.mp4"])
    S0 -->|MP4 avec greffes| S6["Chemin MKV"] --> S7(["Remux MP4<br/>build_dv_mp4_remux"])
  end
  subgraph ENC["ENCODE_DV · réencodage, RPU réinjecté"]
    direction LR
    E1["1 · RPU<br/>extrait"] --> E2["2 · profil 7<br/>→ 8.1"]
    E2 --> E3["3 · vidéo<br/>encodée Annex B"]
    E3 --> E4["4 · RPU<br/>réinjecté"]
    E4 --> E5["5 · audio à part<br/>si transcodé ou secours"]
    E5 --> E6["6 · mkvmerge<br/>.dv-iris.mkv"]
    E6 --> E7(["7 · remux MP4<br/>si sortie MP4"])
  end
  STR ~~~ ENC
  class S0 test
  class S4,S5,S7,E7 dv
""",
      ["Le retrait du RPU laisse l'image intacte bit à bit et conserve un éventuel HDR10+.",
       "Un profil 7 en STRIP_DV sort toujours en MKV : seul dovi_tool remove retire sa couche d'amélioration.",
       "ENCODE_DV exige une base HDR10 et une définition inchangée : le RPU décrit un cadrage image par image.",
       "Cadence déclarée fausse (pièce 3.2) : -r à l'étape 3, sinon le flux brut sort avec trop d'images pour le RPU ; mkvmerge reçoit la même cadence (IE-209).",
       "Les noms indiqués sont ceux de l'arrivée : chaque chemin écrit sous nom.iris_encours et ne renomme qu'une fois la sortie faite (pièce 10).",
       "Le retrait vers MP4 étiquette hvc1 sans risque d'en-tête vide : le filtre dovi_rpu réécrit l'en-tête HEVC depuis les paramètres du flux (IE-205, mesuré)."],
      "tui/screens/run.py:1471 _strip_dv · :1760 _encode_dv · core/dovi.py")

# ── 9. Commande ffmpeg ────────────────────────────────────────────────────────
piece("Commande ffmpeg", "9", "port",
      "La commande garde les images sur la carte graphique quand la source s'y prête",
      "Construction de build_command : exécutable, décodage, mode vidéo, filtres, réglage du débit",
      """
flowchart TD
  B(["build_command"]) --> N0{"SKIP ou<br/>STRIP_DV ?"}
  N0 -->|oui| E0(["Aucune commande"])
  N0 -->|non| N1{"Sortie identique<br/>à la source ?"}
  N1 -->|oui| E1(["Refus"])
  N1 -->|non| N2{"Exécutable"}
  N2 -->|agrandissement| F1["ffmpeg à libplacebo<br/>+ Vulkan"]
  N2 -->|profil 5 converti| F1
  N2 -->|SDR, Vulkan OK<br/>pilote accepté| F1
  N2 -->|autres cas| F3["ffmpeg principal"]
  F1 --> HW
  F3 --> HW{"Décodage"}
  HW -->|tout-carte possible| TP["Intel vpp_qsv<br/>NVIDIA scale_cuda"]
  HW -->|hwaccel admis| HA["-hwaccel"]
  HW -->|sinon| HC["Processeur"]
  TP & HA & HC --> VM{"Mode vidéo"}
  VM -->|DV gardé ou REMUX| VC(["-c:v copy<br/>MP4 HEVC : hvc1, et<br/>hevc_mp4toannexb si<br/>paramètres hors en-tête"])
  VM -->|hdr10_quality| VQ(["libx265 + métadonnées<br/>maxrate = cible"])
  VM -->|standard| FL["Filtres dans l'ordre :<br/>1 · télécinéma ou bwdif<br/>2 · setsar SAR imposé<br/>3 · pixels carrés, scale<br/>4 · si SDR : tonemap + sidedata"]
  FL --> VS(["Encodeur :<br/>NVENC vbr, maxrate 1,5 × cible<br/>libx265 maxrate = cible<br/>10 bits si HDR"])
  class N0,N1,N2,HW,VM test
  class VQ,VS,FL enc
  class VC ok
  class E1 err
  class E0 off
""",
      ["Tout-carte exclu pour : SDR, Dolby Vision, hdr10_quality, désentrelacement, pixels non carrés, taille impaire, codec non lu par la puce.",
       "-hwaccel exclu pour : SDR (libplacebo ou zscale), profil 5, agrandissement, vidéo recopiée, hdr10_quality.",
       "HEVC NVENC sort aussi en 10 bits en SDR si le sondage l'a ouvert ainsi (+0,1 à +0,4 point VMAF mesuré).",
       "Tone mapping SDR sur la carte : ffmpeg à libplacebo présent, accepté par le pilote au lancement (dovi.ffmpeg_dv_pret) et essai Vulkan réussi (une fois par session, dovi.vulkan_ok) ; sinon Hable au processeur. RPU appliqué pour une source DV. Après tout tone mapping, sidedata retire écran de mastering et MaxCLL, que ffmpeg faisait suivre.",
       "-r impose la cadence mesurée quand celle du fichier est fausse (pièce 3.2, IE-209).",
       "hevc_mp4toannexb sur une copie : sans lui, le muxeur MP4 écrit un en-tête hvcC vide, code de retour nul (IE-205)."],
      "core/encoder.py:1230 build_command · :163 filtre_tonemap_sdr · cadence_imposee · :1732 hevc_mp4toannexb · core/dovi.py vulkan_ok, ffmpeg_dv_pret · filtre_tout_puce · regle_debit · _hdr10_quality")

# ── 10. Contrôle ──────────────────────────────────────────────────────────────
piece("Contrôle et fin", "10", "port",
      "Le succès se vérifie sur le fichier produit avant toute suppression de la source",
      "Contrôle de la sortie, suppression de la source, nettoyage",
      """
flowchart TD
  R(["Fin du processus"]) --> C1{"Code 0, sortie lisible<br/>par ffprobe, de la durée<br/>de l'image et du son ?"}
  C1 -->|non| KO
  C1 -->|oui| C2{"Chaque piste audio<br/>≥ 1/10 de la durée ?"}
  C2 -->|non| KO["Échec · sortie partielle<br/>effacée · cause diagnostiquée"]
  C2 -->|oui| PUB{"nom.iris_encours<br/>renommé ?"}
  PUB -->|non| KO2["Échec · sortie complète<br/>gardée, nom provisoire"]
  PUB -->|oui| OK["Succès · vitesse<br/>mesurée enregistrée"]
  OK --> SKP{"Passé par S, ou source<br/>trouée selon ffmpeg ?"}
  SKP -->|oui| KEEPS(["Source gardée"])
  SKP -->|non| DEL{"Suppression choisie,<br/>hors titre de disque ?"}
  DEL -->|non| KEEPS
  DEL -->|oui| RM(["Source supprimée<br/>+ .nfo et images"])
  KO --> LIB
  KO2 --> KEEPS
  KEEPS --> LIB
  RM --> LIB(["Intermédiaires effacés,<br/>fichier suivant"])
  class C1,C2,PUB,SKP,DEL test
  class OK,RM ok
  class KO,KO2 err
""",
      ["La sortie prend son nom entre les contrôles et la suppression : une session coupée ne laisse que nom.iris_encours, jamais un fichier tronqué sous le nom d'une sortie réussie. Renommage : 5 essais, à une seconde d'écart (IE-232).",
       "ffmpeg peut rendre un code nul avec une piste audio amputée : le contrôle relit la sortie.",
       "Une sortie que ffprobe refuse d'ouvrir est un échec et la source reste (IE-205) ; un ffprobe absent ou une durée illisible ne font pas échouer.",
       "Durées de la source et de la sortie : celle de l'image et du son, pas du conteneur qu'un sous-titre allonge (IE-211, IE-223) ; sans durée de piste, fin des derniers paquets (IE-215). ffmpeg muet : son code de retour (IE-217).",
       "Source trouée (Matroska) : ffmpeg saute les données illisibles et peut rendre 0, durée intacte, passages en moins. La source est gardée et le bilan donne les endroits ; en échec, ils sont la cause affichée (IE-228).",
       "Suppression choisie : X à l'accueil pour la session (confirmée, jamais écrite), ou le choix par fichier de l'écran Pistes, qui l'emporte.",
       "Les intermédiaires (audio à part, porteur, chapitres, SRT refaits, mux préalable) sont effacés dans tous les cas ; les pistes recalées seulement après un succès."],
      "tui/screens/run.py:862-927 · :949 _publier · core/decision.py:1886 publier · tui/screens/run.py:958 _supprimer_source · :930 _audio_vide · core/encoder.py:696 defaut_sortie · :516 source_abimee · :542 arret_muet · core/scanner.py:847 _duree_image_et_son · :885 _fin_image_et_son")


# ── Vue d'ensemble A3 (--a3) ──────────────────────────────────────────────────
# Les 22 pièces ramenées à une page A3 paysage : chaque test est gardé, les
# libellés sont raccourcis et les étapes linéaires fusionnées. Les seuils et
# les exceptions restent dans les pièces. À revoir avec elles quand le code change.
A3_TITRE = "Un fichier traverse onze blocs de tests, de l'outil manquant au contrôle de la sortie"
A3_SOUS_TITRE = ("Vue condensée des 22 pièces du document A4, qui détaille seuils et exceptions. "
                 "Tout changement manuel de piste ou de réglage relance les blocs 3 à 8.")
A3_BLOCS = [
    ("1 · Lancement et entrée · 2, 3.1", """
flowchart TB
  a1{"config.toml<br/>lisible ?"} -->|non| a2["Réglages<br/>par défaut"]
  a1 -->|oui| a3{"ffmpeg et<br/>ffprobe ?"}
  a2 --> a3
  a3 -->|non| a4["Installation<br/>proposée, SHA256"]
  a4 --> a5{"Présents ?"}
  a5 -->|non| a6(["Arrêt"])
  a5 -->|oui| a7["Outils optionnels<br/>absents : branches<br/>fermées · encodeurs<br/>matériels sondés"]
  a3 -->|oui| a7
  a7 --> a8{"Extension<br/>vidéo ou .iso ?"}
  a8 -->|non| a9["Non listé"]
  a8 -->|oui| a10{"Intermédiaire<br/>ou sortie -iris ?"}
  a10 -->|oui| a11["Grisé, hors<br/>sélection"]
  a10 -->|non| a12{"Disque ISO,<br/>BDMV, VIDEO_TS ?"}
  a12 -->|oui| a13["Un titre =<br/>une source"]
  a12 -->|non| a14{"ffprobe lit un<br/>flux vidéo ?"}
  a13 --> a14
  a14 -->|non| a15(["Illisible"])
  a14 -->|oui| a16(["Source"])
  class a1,a3,a5,a8,a10,a12,a14 test
  class a6,a15 err
  class a9,a11 off
  class a16 ok
"""),
    ("2 · Analyse · 3.2, 3.3", """
flowchart TB
  b1{"rawvideo à<br/>fourcc nul ?"} -->|oui| b2["Codec lu au<br/>1er paquet"]
  b1 -->|non| b3["Débit de la vidéo<br/>seule : flux, BPS,<br/>conteneur − pistes"]
  b2 --> b3
  b3 --> b20{"Plus de 60 i/s<br/>déclarées ?"}
  b20 -->|oui| b21["Cadence lue sur<br/>les horodatages"]
  b20 -->|non| b4{"m2ts sans<br/>langue ?"}
  b21 --> b4
  b4 -->|oui| b5["Langues par<br/>mkvmerge -J"]
  b4 -->|non| b6{"Sous-titre<br/>WebVTT brut ?"}
  b5 --> b6
  b6 -->|oui| b7["Refait en SRT"]
  b6 -->|non| b8{"HEVC sans<br/>VPS/SPS/PPS ?"}
  b7 --> b8
  b8 -->|oui| b9["parametres_<br/>hors_entete"]
  b8 -->|non| b10["HDR10 et profil<br/>Dolby Vision lus"]
  b9 --> b10
  b10 --> b11{"SD sans SAR<br/>fiable ?"}
  b11 -->|oui| b12["SAR estimé<br/>4:3, 16:9 ou<br/>indéterminé"]
  b11 -->|non| b13{"≤ 576 lignes,<br/>25 / 29,97 i/s ?"}
  b12 --> b13
  b13 -->|oui| b14{"idet : peigne<br/>sous 10 % ?"}
  b14 -->|non| b15{"fieldmatch :<br/>≤ 15 % ?"}
  b14 -->|oui| b16["PROGRESSIF"]
  b15 -->|oui| b17["TELECINE"]
  b15 -->|non| b18["ENTRELACE"]
  b13 -->|non| b19(["VideoInfo"])
  b16 & b17 & b18 --> b19
  class b1,b20,b4,b6,b8,b11,b13,b14,b15 test
  class b19 ok
"""),
    ("3 · Vidéo : agrandissement et cadre · 4.1, 4.2", """
flowchart TB
  c1{"Agrandissement<br/>demandé ?"} -->|oui| c2{"Source SD ?"}
  c2 -->|oui| c3{"palier_cible"}
  c3 -->|agrandir| c4{"Refus ? HDR,<br/>libplacebo, pilote,<br/>Vulkan"}
  c4 -->|non| c5(["Super-résolution<br/>1080p HEVC 2 500k<br/>480p, 720p H.264"])
  c1 -->|non| c6
  c2 -->|non| c6
  c3 -->|"cadre 1080p,<br/>hors 1,2 à 2,7"| c6
  c4 -->|oui| c6{"Cadre<br/>_resolve_limits"}
  c6 --> c7["4K + keep_4k : natif<br/>4K : 1080p<br/>≈ 1080p : natif<br/>reste : 720p"]
  c7 --> c8{"Dolby<br/>Vision ?"}
  c8 -->|oui| c9["dv_action : dv,<br/>hdr10 ou sdr"]
  c8 -->|non| c10{"Profil 5 sans<br/>libplacebo ?"}
  c9 --> c10
  c10 -->|oui| c11(["SKIP"])
  c10 -->|non| c12["Base : H.264 sous<br/>1080 hors HDR,<br/>sinon HEVC"]
  c12 --> c13{"dv_action DV<br/>et HEVC ?"}
  c13 -->|oui| c14{"peut_reencoder<br/>_en_dv ?"}
  c14 -->|oui| c15["ENCODE_DV"]
  c14 -->|non| c16["Vidéo recopiée"]
  c13 -->|non| c17(["Cas 1 à 3"])
  c15 & c16 --> c17
  class c1,c2,c3,c4,c6,c8,c10,c13,c14 test
  class c5,c12 enc
  class c9,c15,c16 dv
  class c11 off
"""),
    ("4 · Vidéo : cas 1 à 3 · 4.3", """
flowchart TB
  d1{"1 bis · débit<br/>inconnu ?"} -->|oui| d2(["Réencodage<br/>au débit cible"])
  d1 -->|non| d3{"1 ter · H.264,<br/>convert_h264 ?"}
  d3 -->|oui| d4(["HEVC à 0,70<br/>à 0,85 × source,<br/>borné"])
  d3 -->|non| d5{"1 · débit > cible<br/>+ 10 % ?"}
  d5 -->|oui| d6(["Réencodage<br/>au débit cible"])
  d5 -->|non| d7{"2 · au-delà<br/>du cadre ?"}
  d7 -->|oui| d8(["Réduction au cadre<br/>4K : 0,85 × source,<br/>borné"])
  d7 -->|non| d9{"3 · ni h264<br/>ni hevc ?"}
  d9 -->|oui| d10(["Réencodage<br/>débit source"])
  d9 -->|non| d11{"HDR10 voulu,<br/>RPU retirable ?"}
  d11 -->|oui| d12(["STRIP_DV"])
  d11 -->|non| d13(["SKIP"])
  class d1,d3,d5,d7,d9,d11 test
  class d2,d4,d6,d8,d10 enc
  class d12 dv
  class d13 off
"""),
    ("5 · Audio : sélection · 5.1", """
flowchart TB
  e1{"Codec<br/>unknown ?"} -->|oui| e2(["Exclue"])
  e1 -->|non| e3{"Sélection<br/>manuelle ?"}
  e3 -->|oui| e4{"Cochée ?"}
  e4 -->|non| e2
  e4 -->|oui| e9
  e3 -->|non| e5{"copier_pistes ?"}
  e5 -->|oui| e9
  e5 -->|non| e6{"Paire HD<br/>+ cœur ?"}
  e6 -->|"HD sans preserve,<br/>cœur avec"| e2
  e6 -->|sinon| e7{"Piste<br/>originale ?"}
  e7 -->|oui| e9
  e7 -->|non| e8{"Langue déclarée<br/>et non voulue ?"}
  e8 -->|oui| e2
  e8 -->|non| e9(["Retenue"])
  class e1,e3,e4,e5,e6,e7,e8 test
  class e2 off
  class e9 ok
"""),
    ("6 · Audio : codec et secours · 5.2, 5.3", """
flowchart TB
  f1{"copier_pistes ?"} -->|oui| f14{"Déjà<br/>en AAC ?"}
  f14 -->|oui| f2["COPY"]
  f14 -->|non| f15["AAC, canaux gardés,<br/>débit source max"]
  f1 -->|non| f3{"Sans<br/>perte ?"}
  f3 -->|oui| f4{"preserve_<br/>hd_audio ?"}
  f4 -->|oui| f2
  f3 -->|non| f5{"AAC, AC3, E-AC3<br/>compatibles ?"}
  f5 -->|oui| f2
  f4 -->|non| f6
  f5 -->|non| f6{"TrueHD, DTS<br/>vers AC3 / E-AC3 ?"}
  f6 -->|oui| f7["Débit source,<br/>640k / 1 024k max"]
  f6 -->|non| f8{"Canaux ?"}
  f8 -->|1, 2| f9["AAC"]
  f8 -->|3 et +| f10["AC3 / E-AC3<br/>7.1 → 5.1"]
  f2 & f7 & f9 & f10 & f15 --> f11{"Secours AAC ?<br/>sortie non AAC,<br/>pas d'AAC de<br/>même langue"}
  f11 -->|oui| f12(["AAC stéréo<br/>avant, par défaut"])
  f11 -->|non| f13(["Pas de secours"])
  class f1,f14,f3,f4,f5,f6,f8,f11 test
  class f2 ok
  class f7,f9,f10,f12,f15 enc
  class f13 off
"""),
    ("7 · Sous-titres et remux · 6.1, 6.2", """
flowchart TB
  g1{"Sélection<br/>manuelle ?"} -->|oui| g6
  g1 -->|non| g2{"Télétexte ?"}
  g2 -->|oui| g3(["Écarté"])
  g2 -->|non| g4{"copier_pistes ?"}
  g4 -->|oui| g10
  g4 -->|non| g5{"Langue non voulue<br/>ou image doublée<br/>par un texte ?"}
  g5 -->|oui| g3
  g5 -->|non| g6["Retenu"]
  g6 --> g7{"PGS, VobSub fr/en<br/>et seconv ?"}
  g7 -->|oui| g8["SRT par OCR"]
  g7 -->|non| g9{"ASS et<br/>ass_to_srt ?"}
  g9 -->|oui| g11["SRT converti,<br/>+ ASS si gardé"]
  g9 -->|non| g10["Tel quel"]
  g8 & g10 & g11 --> g12{"Motif de remux ?<br/>audio, secours, PGS,<br/>OCR, ASS, SAR"}
  g12 -->|"SKIP, oui"| g13(["REMUX"])
  g12 -->|"REMUX, non"| g14(["Décision<br/>vidéo refaite"])
  g12 -->|sinon| g15(["Inchangée"])
  class g1,g2,g4,g5,g7,g9,g12 test
  class g3,g15 off
  class g6,g8,g10,g11,g13 ok
"""),
    ("8 · Conteneur et nom · 6.3, 7", """
flowchart TB
  h1{"container<br/>= mkv ?"} -->|oui| h2["MKV"]
  h1 -->|non| h3{"STRIP_DV profil 7,<br/>sans perte copié<br/>ou greffe MKV ?"}
  h3 -->|oui| h2
  h3 -->|non| h4{"Image ou ASS<br/>restant ?"}
  h4 -->|oui| h2
  h4 -->|non| h5["MP4"]
  h2 & h5 --> h6["Nom : marques,<br/>groupe, définition,<br/>codec dépassés<br/>retirés"]
  h6 --> h7["HDR, audio,<br/>agrandissement<br/>réécrits"]
  h7 --> h8["Suffixe .hevc-iris,<br/>.dv-iris, .remux-iris…"]
  h8 --> h9{"Collision ?"}
  h9 -->|oui| h10["Numéroté (2)"]
  h9 -->|non| h11(["Nom figé"])
  h10 --> h11
  class h1,h3,h4,h9 test
  class h2,h5,h11 ok
"""),
    ("9 · Aiguillage · 8.1, 8.2, 8.4", """
flowchart TB
  i1{"SKIP sans<br/>greffe ?"} -->|oui| i2(["Ignoré"])
  i1 -->|non| i3{"SKIP<br/>+ greffes ?"}
  i3 -->|oui| i4(["Mux mkvmerge"])
  i3 -->|non| i5{"Titre de<br/>disque ?"}
  i5 -->|oui| i6{"DV, ou<br/>extraction KO ?"}
  i6 -->|oui| i7(["Erreur"])
  i6 -->|non| i8
  i5 -->|non| i8{"Dolby<br/>Vision ?"}
  i8 -->|STRIP_DV| i9(["dovi_tool remove<br/>.hdr10-iris"])
  i8 -->|ENCODE_DV| i10(["RPU extrait,<br/>réinjecté, .dv-iris"])
  i8 -->|non| i11{"Greffe<br/>étirée ?"}
  i11 -->|oui| i12{"Mux préalable<br/>réussi ?"}
  i12 -->|non| i7
  i12 -->|oui| i13
  i11 -->|non| i13["Passe audio, porteur<br/>MKV, sous-titres<br/>refaits si besoin"]
  i13 --> i14(["build_command"])
  class i1,i3,i5,i6,i8,i11,i12 test
  class i2 off
  class i4 ok
  class i7 err
  class i9,i10 dv
"""),
    ("10 · Commande ffmpeg · 9, 8.3", """
flowchart TB
  j1{"Exécutable"} -->|"agrandir, profil 5,<br/>SDR Vulkan OK"| j2["ffmpeg à<br/>libplacebo"]
  j1 -->|sinon| j3["ffmpeg<br/>principal"]
  j2 & j3 --> j4["Décodage :<br/>tout-carte, -hwaccel<br/>ou processeur"]
  j4 --> j5{"Mode<br/>vidéo"}
  j5 -->|"DV gardé,<br/>REMUX"| j6["-c:v copy"]
  j5 -->|hdr10_quality| j7["libx265"]
  j5 -->|standard| j8["Filtres :<br/>désentrelacement,<br/>SAR, scale, tonemap"]
  j8 --> j9["NVENC ou libx265<br/>10 bits si HDR"]
  j6 & j7 & j9 --> j10{"Code 0 ?"}
  j10 -->|non| j11{"Tout-carte,<br/>1re fois ?"}
  j11 -->|oui| j12["Relance, filtres<br/>au processeur"]
  j12 --> j10
  j11 -->|non| j13(["Contrôle"])
  j10 -->|oui| j13
  class j1,j5,j10,j11 test
  class j6 ok
  class j7,j8,j9,j12 enc
"""),
    ("11 · Contrôle et fin · 10", """
flowchart TB
  k1{"Sortie lisible,<br/>durée et pistes<br/>audio complètes ?"} -->|non| k2["Échec : sortie<br/>partielle effacée"]
  k1 -->|oui| k3["Renommée depuis<br/>.iris_encours : succès"]
  k3 --> k4{"Suppression choisie,<br/>non passé par S,<br/>source non trouée,<br/>hors disque ?"}
  k4 -->|oui| k5["Source supprimée<br/>+ .nfo, images"]
  k4 -->|non| k6["Source gardée"]
  k2 & k5 & k6 --> k7["Intermédiaires<br/>effacés"]
  k7 --> k8(["Fichier suivant"])
  class k1,k4 test
  class k2 err
  class k3,k5 ok
  class k6 off
"""),
]


# ─── Rendu HTML ───────────────────────────────────────────────────────────────

def e(t):
    return html.escape(t, quote=False)


SYNTHESE = [
    ("Deux outils bloquants",
     "Sans ffmpeg ni ffprobe, l'application s'arrête. Chaque outil optionnel absent (dovi_tool, mkvmerge, ffmpeg à libplacebo, seconv) ferme une branche précise de la décision, avec un message."),
    ("Un débit mesuré sur la vidéo seule",
     "Le débit comparé à la cible exclut l'audio et les sous-titres. Une tolérance de 10 % ne joue que vers le haut : une source sous la cible n'est jamais réencodée pour son débit. Paliers et règles (H.264, 4K réduite, SD agrandie) sont mesurés."),
    ("Un ordre strict des cas vidéo",
     "Débit inconnu, H.264 à convertir, débit trop élevé, définition trop grande, codec non lisible, puis retrait du RPU : le premier cas qui répond l'emporte. Le SKIP vient en dernier."),
    ("Un SKIP n'est pas définitif",
     "Il devient REMUX dès qu'une piste ferait transcoder la chaîne de lecture : audio à convertir, secours AAC à ajouter, sous-titre image doublé ou à l'OCR, ASS converti, SAR à déclarer."),
    ("Aucune piste perdue en silence",
     "Le MP4 est préféré quand tout y tient. Il cède au MKV dès qu'une piste retenue ne pourrait pas y figurer sans être écartée."),
    ("Un succès vérifié, pas supposé",
     "La sortie est relue (présence, lisibilité, durée, pistes audio) avant d'être déclarée réussie et avant toute suppression de la source. Une source que ffmpeg a dite trouée est gardée."),
]

LEGENDE = [
    ("#FFFFFF", "#051C2C", "Test : la question posée par le code"),
    ("#2251FF", "#1A3FCC", "Réencodage de l'image"),
    ("#D3F1FB", "#00A9F4", "Copie, remux ou issue favorable"),
    ("#051C2C", "#051C2C", "Traitement Dolby Vision"),
    ("#EFEFEF", "#9A9A9A", "Rien à faire, écarté ou ignoré"),
    ("#FBE3E3", "#C8102E", "Erreur ou refus"),
    ("#F4F6F9", "#8DA0B3", "Étape de traitement"),
]


def page_piece(p):
    notes = "".join(f"<li>{e(n)}</li>" for n in p["notes"])
    # Tests en hexagone : un losange multiligne prend deux fois la hauteur.
    source_m = re.sub(r'(\b\w+)\{"(.*?)"\}', r'\1{{"\2"}}', p["mermaid"])
    code = e(source_m + "\n" + CLASSES)
    return f"""
<section class="page {p['orient']}">
  <div class="run"><span>IRIS Encode · Arbre de décision</span><span>{e(p['chap'])}</span></div>
  <div class="exhibit">Pièce {e(p['num'])}</div>
  <h2 class="action">{e(p['titre'])}</h2>
  <p class="sub">{e(p['sous_titre'])}</p>
  <div class="fig"><pre class="mermaid">{code}</pre></div>
  {'<ul class="notes">' + notes + '</ul>' if notes else ''}
  <p class="source"><b>Source :</b> code IRIS Encode v{RELEVE} — {e(p['source'])}</p>
</section>"""


def sommaire():
    lignes, vus = [], set()
    for p in PIECES:
        chap = e(p["chap"]) if p["chap"] not in vus else ""
        lignes.append(f"<tr><td class='num'>{e(p['num'])}</td><td>{chap}</td><td>{e(p['titre'])}</td></tr>")
        vus.add(p["chap"])
    return "\n".join(lignes)


def legende():
    return "".join(
        f"<div class='lg'><span class='sw' style='background:{f};border-color:{c}'></span>{e(t)}</div>"
        for f, c, t in LEGENDE)


CSS = """
@page { size: A4 portrait; margin: 14mm 16mm 16mm 16mm;
  @bottom-left { content: "IRIS Encode · Arbre de décision · v__RELEVE__"; font-family: Arial, sans-serif; font-size: 7.5pt; color: #757575; }
  @bottom-right { content: counter(page) " / " counter(pages); font-family: Arial, sans-serif; font-size: 7.5pt; color: #757575; } }
@page land { size: A4 landscape; margin: 12mm 16mm 14mm 16mm; }
@page cover { margin: 0;
  @bottom-left { content: none; } @bottom-right { content: none; } }
:root { --navy:#051C2C; --blue:#2251FF; --cyan:#00A9F4; --grey:#757575; --rule:#D0D0D0; }
* { box-sizing: border-box; }
html, body { margin: 0; padding: 0; background: #fff; color: var(--navy); font-family: Arial, Helvetica, sans-serif; font-size: 9.5pt; line-height: 1.4; -webkit-print-color-adjust: exact; print-color-adjust: exact; }
.page { width: 178mm; height: 266mm; display: flex; flex-direction: column; break-after: page; overflow: hidden; }
.page.land { page: land; width: 265mm; height: 183mm; }
section:last-of-type { break-after: auto; }
.run { display: flex; justify-content: space-between; font-size: 7.5pt; color: var(--grey); text-transform: uppercase; letter-spacing: .06em; border-bottom: 0.5pt solid var(--rule); padding-bottom: 2mm; margin-bottom: 5mm; }
.exhibit { font-size: 8.5pt; font-weight: bold; color: var(--blue); text-transform: uppercase; letter-spacing: .08em; margin-bottom: 1.5mm; }
h1, h2, .action { font-family: Georgia, "Times New Roman", serif; font-weight: normal; color: var(--navy); margin: 0; }
.action { font-size: 17pt; line-height: 1.2; margin-bottom: 1.5mm; }
.sub { margin: 0 0 3mm; color: var(--grey); font-size: 9.5pt; }
.fig { flex: 1 1 auto; min-height: 0; display: flex; align-items: center; justify-content: center; border-top: 1.5pt solid var(--navy); padding-top: 3mm; overflow: hidden; }
.fig pre.mermaid { margin: 0; font-family: Arial, sans-serif; }
.fig svg { display: block; }
.notes { margin: 3mm 0 0; padding: 2.5mm 0 0 4.5mm; border-top: 0.5pt solid var(--rule); font-size: 8.5pt; display: grid; gap: 1mm; }
.notes li::marker { color: var(--blue); }
.source { margin: 2mm 0 0; font-size: 7.5pt; color: var(--grey); }
.source b { color: var(--navy); }
.cover { page: cover; height: 297mm; break-after: page; background: var(--navy); color: #fff; display: flex; flex-direction: column; justify-content: space-between; padding: 26mm 22mm 22mm; position: relative; overflow: hidden; }
.cover .band { position: absolute; right: -40mm; top: 0; width: 110mm; height: 297mm; background: linear-gradient(160deg, #2251FF 0%, #00A9F4 100%); transform: skewX(-14deg); }
.cover .top { position: relative; font-size: 9pt; letter-spacing: .14em; text-transform: uppercase; color: #B9C6D2; }
.cover .mid { position: relative; max-width: 125mm; }
.cover h1 { color: #fff; font-size: 34pt; line-height: 1.08; margin-bottom: 8mm; }
.cover .lead { font-size: 12pt; line-height: 1.45; color: #DCE4EC; }
.cover .bot { position: relative; font-size: 9pt; color: #B9C6D2; display: grid; gap: 1.5mm; max-width: 125mm; }
.cover .bot b { color: #fff; font-weight: normal; }
.text h2.t { font-size: 22pt; margin-bottom: 6mm; }
.text p.lead { font-size: 11pt; max-width: 165mm; margin: 0 0 6mm; }
table.toc { width: 100%; border-collapse: collapse; font-size: 8.8pt; line-height: 1.3; }
table.toc td { padding: 1.2mm 2mm; border-bottom: 0.5pt solid var(--rule); vertical-align: top; }
table.toc td.num { color: var(--blue); font-weight: bold; width: 12mm; }
table.toc td:nth-child(2) { width: 42mm; color: var(--grey); }
.legend { display: grid; grid-template-columns: 1fr 1fr; gap: 2.5mm 8mm; margin: 2mm 0 7mm; font-size: 9pt; }
.lg { display: flex; align-items: center; gap: 3mm; }
.sw { width: 9mm; height: 5.5mm; border: 1.4pt solid; border-radius: 1mm; flex: none; }
.how { display: grid; gap: 2mm; font-size: 9.5pt; max-width: 170mm; margin: 0; padding-left: 4.5mm; }
.keys { display: grid; grid-template-columns: 1fr 1fr; gap: 7mm 10mm; margin-top: 4mm; }
.key { border-top: 2pt solid var(--blue); padding-top: 3mm; }
.key .k { font-size: 8pt; color: var(--blue); font-weight: bold; letter-spacing: .08em; }
.key h3 { font-family: Georgia, serif; font-weight: normal; font-size: 13pt; margin: 1.5mm 0 2mm; }
.key p { margin: 0; font-size: 9.5pt; color: #2B3A47; }
table.man { width: 100%; border-collapse: collapse; font-size: 9pt; margin-top: 2mm; }
table.man th { text-align: left; font-size: 8pt; text-transform: uppercase; letter-spacing: .06em; color: var(--grey); border-bottom: 1.5pt solid var(--navy); padding: 2mm; }
table.man td { padding: 2.2mm 2mm; border-bottom: 0.5pt solid var(--rule); vertical-align: top; }
table.man td:first-child { color: var(--blue); font-weight: bold; white-space: nowrap; }
code { font-family: Consolas, "Courier New", monospace; font-size: .92em; }
"""

JS = r"""
mermaid.initialize({
  startOnLoad: false, securityLevel: 'loose', theme: 'base',
  themeVariables: { fontFamily: 'Arial, Helvetica, sans-serif', fontSize: '15px',
    primaryColor: '#F4F6F9', primaryBorderColor: '#8DA0B3', primaryTextColor: '#051C2C',
    lineColor: '#051C2C', edgeLabelBackground: '#FFFFFF', tertiaryColor: '#FFFFFF',
    clusterBkg: '#F6F8FB', clusterBorder: '#B7C3CF', titleColor: '#051C2C' },
  flowchart: { htmlLabels: true, curve: 'basis', nodeSpacing: 22, rankSpacing: 26,
               padding: 10, useMaxWidth: false, diagramPadding: 4 }
});
window.__fit = [];
(async () => {
  // Pas d'attente de document.fonts.ready : elle attend la fin du chargement,
  // que l'image /attendre retient jusqu'ici. Polices système seulement.
  await mermaid.run({ querySelector: 'pre.mermaid' });
  document.querySelectorAll('.fig').forEach((fig) => {
    const svg = fig.querySelector('svg');
    const vb = svg.viewBox.baseVal;
    const aw = fig.clientWidth, ah = fig.clientHeight - 12;
    const echelle = Math.min(aw / vb.width, ah / vb.height, 1.0);
    svg.style.maxWidth = 'none';
    svg.setAttribute('width', (vb.width * echelle).toFixed(1));
    svg.setAttribute('height', (vb.height * echelle).toFixed(1));
    const num = fig.closest('.page').querySelector('.exhibit').textContent;
    window.__fit.push({ num, echelle: +echelle.toFixed(3), corps_pt: +(15 * echelle * 0.75).toFixed(2), w: Math.round(vb.width), h: Math.round(vb.height) });
  });
  document.body.setAttribute('data-ready', '1');
})().catch((err) => { window.__fit = { erreur: String(err && err.message || err) }; })
  .finally(() => fetch('/pret', { method: 'POST', body: JSON.stringify(window.__fit) }));
"""



def construire_html(date_doc: str) -> str:
    """Le document complet ; l'image /attendre retient le chargement jusqu'au rendu."""
    pieces = "\n".join(page_piece(p) for p in PIECES)
    keys = "".join(f"<div class='key'><div class='k'>{i:02d}</div><h3>{e(t)}</h3><p>{e(x)}</p></div>"
                   for i, (t, x) in enumerate(SYNTHESE, 1))
    doc = f"""<!doctype html>
<html lang="fr"><head><meta charset="utf-8">
<title>IRIS Encode — Arbre de décision du traitement d'un fichier vidéo</title>
<style>{CSS.replace("__RELEVE__", RELEVE)}</style>
<script src="https://cdn.jsdelivr.net/npm/mermaid@10.9.1/dist/mermaid.min.js"></script>
</head><body>
<img src="/attendre" alt="" style="display:none">

<section class="cover">
  <div class="band"></div>
  <div class="top">Document de référence technique · {date_doc}</div>
  <div class="mid">
    <h1>IRIS Encode<br/>Arbre de décision du traitement d'un fichier vidéo</h1>
    <p class="lead">Tous les tests et décisions appliqués à un fichier vidéo quelconque, de son entrée dans l'application jusqu'au fichier produit, relevés dans le code source.</p>
  </div>
  <div class="bot">
    <div><b>Version analysée :</b> IRIS Encode {RELEVE}</div>
    <div><b>Périmètre :</b> lancement, analyse, décisions vidéo, audio, sous-titres, conteneur, nommage, exécution et contrôle</div>
  </div>
</section>

<section class="page text">
  <div class="run"><span>IRIS Encode · Arbre de décision</span><span>Sommaire</span></div>
  <h2 class="t">Sommaire</h2>
  <table class="toc">
    <tr><td class="num">—</td><td>Lecture</td><td>Comment lire les pièces · Synthèse</td></tr>
    {sommaire()}
    <tr><td class="num">A</td><td>Annexe</td><td>Interventions manuelles · Périmètre et méthode</td></tr>
  </table>
</section>

<section class="page text">
  <div class="run"><span>IRIS Encode · Arbre de décision</span><span>Lecture</span></div>
  <h2 class="t">Comment lire les pièces</h2>
  <p class="lead">Chaque pièce représente un fragment de l'arbre de décision, dans l'ordre où le code l'évalue. Son titre énonce ce qu'il faut en retenir ; la ligne de source renvoie aux fonctions concernées.</p>
  <div class="legend">{legende()}</div>
  <ul class="how">
    <li>Les hexagones sont des tests ; l'étiquette d'une flèche donne la réponse qui mène à sa branche.</li>
    <li>Les formes arrondies marquent une issue : une action décidée, un renvoi vers une autre pièce ou un arrêt.</li>
    <li>Les flèches en pointillé (pièce 2) relient un outil absent à la fonction qu'il désactive.</li>
    <li>Les noms en police technique (<code>decide_video</code>, <code>preserve_hd_audio</code>…) sont ceux du code et des clés de profil.</li>
  </ul>
  <h2 class="t" style="margin-top:9mm">Synthèse</h2>
  <div class="keys">{keys}</div>
</section>

{pieces}

<section class="page text">
  <div class="run"><span>IRIS Encode · Arbre de décision</span><span>Annexe</span></div>
  <div class="exhibit">Annexe A</div>
  <h2 class="action">Sept gestes manuels modifient l'arbre ; chacun relance la décision</h2>
  <p class="sub">Les réglages explicites sont reposés avant chaque réanalyse (appliquer_reglages)</p>
  <table class="man">
    <tr><th>Écran</th><th>Geste</th><th>Effet sur l'arbre</th></tr>
    <tr><td>Accueil</td><td>N · Niveau, Ctrl+U · Agrandir, X · Supprimer, B · Options</td><td>Choix de session, jamais écrits : niveau du preset (basic, standard, high), agrandissement des SD, suppression des sources (confirmée), options du preset en mode manuel. Le profil effectif en découle.</td></tr>
    <tr><td>Accueil</td><td>Cocher une ligne SKIP</td><td>Forcée en HEVC, ou en H.264 sous la tranche 1080p hors HDR, au débit source (<code>force_skip_to_encode</code>). Une ligne REMUX cochée part en remux.</td></tr>
    <tr><td>Pistes, Assistant</td><td>Cocher ou décocher des pistes</td><td>La sélection manuelle fait foi, sauf codec audio inconnu et télétexte ; l'ajustement SKIP ⇄ REMUX est refait.</td></tr>
    <tr><td>Pistes, Assistant</td><td>Changer le codec ou le débit</td><td><code>choisir_codec</code> ; H.264 sur une source HDR la fait passer en SDR.</td></tr>
    <tr><td>Pistes, Assistant</td><td>P · Proportion</td><td>SAR douteux : 4:3, 16:9 ou tel quel (<code>choisir_sar</code>) ; décision vidéo et nom recalculés.</td></tr>
    <tr><td>Aperçu</td><td>U · Agrandir</td><td>Active ou retire la super-résolution pour ce fichier, en une ou deux passes.</td></tr>
    <tr><td>Pistes</td><td>F9 · Piste externe</td><td>Ajoute une greffe : sur un SKIP, elle donne un mux ; étirée, elle impose un mux préalable.</td></tr>
  </table>
  <h2 class="action" style="margin-top:10mm">Périmètre et méthode</h2>
  <ul class="how" style="margin-top:3mm">
    <li>Relevé sur le code d'IRIS Encode {RELEVE} : <code>core/decision.py</code>, <code>core/encoder.py</code>, <code>core/scanner.py</code>, <code>core/preflight.py</code>, <code>tui/screens/run.py</code>, recoupés avec la spécification <code>iris_encode_spec.md</code>.</li>
    <li>Hors périmètre : la jonction de parties, le téléchargement YouTube, la recherche OpenSubtitles et le recalage d'une piste. Ce sont des préparations de sources, pas des décisions sur le fichier traité.</li>
    <li>Les seuils cités (10 %, 1 800 s, 640k, 1 024k…) sont les valeurs par défaut du code au moment du relevé ; plusieurs se règlent dans le profil ou dans <code>config.toml</code>.</li>
  </ul>
</section>

<script>{JS}</script>
</body></html>"""
    return doc


CSS_A3 = """
@page { size: A3 landscape; margin: 9mm 11mm 9mm 11mm;
  @bottom-left { content: none; } @bottom-right { content: none; } }
.page.a3 { width: 398mm; height: 278mm; break-after: auto; }
.a3 .action { font-size: 15pt; }
.a3 .run { margin-bottom: 2mm; padding-bottom: 1.5mm; }
.a3 .sub { margin-bottom: 2mm; }
.a3 .grille { flex: 1 1 auto; min-height: 0; border-top: 1.5pt solid var(--navy); padding-top: 2.5mm; display: flex; flex-wrap: wrap; align-content: flex-start; justify-content: space-between; gap: 0 1.8mm; overflow: hidden; }
.a3 .coupure { flex-basis: 100%; height: 0; }
.a3 .bloc { margin-bottom: 1.8mm; background: #F6F8FB; border: 0.5pt solid #B7C3CF; border-radius: 1.5mm; padding: 1mm 1.2mm 1.2mm; display: flex; flex-direction: column; align-items: center; }
.a3 .bloc h3 { align-self: stretch; display: flex; justify-content: space-between; gap: 3mm; margin: 0; font-size: 8pt; line-height: 1.2; color: var(--navy); white-space: nowrap; }
.a3 .bloc .p { align-self: stretch; margin: 0 0 1mm; font-size: 7pt; line-height: 1.2; color: var(--grey); white-space: nowrap; }
.a3 .bloc h3 .s { color: var(--blue); }
.a3 .bloc pre.mermaid { margin: 0; font-family: Arial, sans-serif; }
.a3 .bloc svg { display: block; }
.a3 .bas { display: flex; justify-content: space-between; align-items: flex-end; gap: 8mm; margin-top: 1.5mm; }
.a3 .legend .lg { gap: 2mm; }
.a3 .legend { display: flex; flex-wrap: wrap; gap: 1.5mm 6mm; margin: 0; font-size: 8pt; }
.a3 .sw { width: 6mm; height: 3.5mm; border-width: 1pt; }
.a3 .source { margin: 0; text-align: right; }
"""

# Une échelle commune à tous les blocs : la plus grande qui laisse les blocs,
# rangés dans l'ordre en rangées successives, tenir dans la grille.
JS_A3 = r"""
mermaid.initialize({
  startOnLoad: false, securityLevel: 'loose', theme: 'base',
  themeVariables: { fontFamily: 'Arial, Helvetica, sans-serif', fontSize: '15px',
    primaryColor: '#F4F6F9', primaryBorderColor: '#8DA0B3', primaryTextColor: '#051C2C',
    lineColor: '#051C2C', edgeLabelBackground: '#FFFFFF', tertiaryColor: '#FFFFFF' },
  flowchart: { htmlLabels: true, curve: 'basis', nodeSpacing: 8, rankSpacing: 13,
               padding: 5, useMaxWidth: false, diagramPadding: 2 }
});
window.__fit = [];
(async () => {
  await mermaid.run({ querySelector: 'pre.mermaid' });
  const grille = document.querySelector('.grille');
  const cs = getComputedStyle(grille);
  const W = grille.clientWidth, H = grille.clientHeight - parseFloat(cs.paddingTop) - 2;
  const gx = parseFloat(cs.columnGap);
  const gy = parseFloat(getComputedStyle(grille.querySelector('.bloc')).marginBottom);
  // Chaque bloc est dessiné deux fois, de haut en bas et de gauche à droite.
  const blocs = [...grille.querySelectorAll('.bloc')].map((b) => {
    const h3 = b.querySelector('h3');
    const bs = getComputedStyle(b);
    const px = parseFloat(bs.paddingLeft) + parseFloat(bs.paddingRight) + 2;
    // Titre sur deux lignes qui ne se replient pas : hauteur fixe, largeur plancher.
    const p = b.querySelector('.p');
    const py = parseFloat(bs.paddingTop) + parseFloat(bs.paddingBottom) + 2 + h3.offsetHeight + p.offsetHeight + parseFloat(getComputedStyle(p).marginBottom);
    // Largeur du contenu, pas de la boîte (étirée tant que le bloc n'a pas de largeur).
    const largeur = (el) => { const r = document.createRange(); r.selectNodeContents(el); return r.getBoundingClientRect().width; };
    const tw = Math.max([...h3.children].reduce((t, c) => t + largeur(c), 0) + parseFloat(getComputedStyle(h3).columnGap || 0), largeur(p)) + px + 1;
    const vues = [...b.querySelectorAll('svg')].map((svg) => ({ svg, w: svg.viewBox.baseVal.width, h: svg.viewBox.baseVal.height }));
    return { b, vues, px, py, tw };
  });
  // Coupures de rangées au mieux (et non au plus tôt) : hauteur totale minimale.
  const tient = (s, choix, coupures) => {
    const n = blocs.length;
    const dims = blocs.map((k, i) => { const v = k.vues[choix[i]]; return [Math.max(v.w * s + k.px, k.tw), v.h * s + k.py]; });
    const mini = new Array(n + 1).fill(Infinity), suite = new Array(n + 1).fill(n);
    mini[n] = -gy;
    for (let i = n - 1; i >= 0; i--) {
      let x = -gx, rang = 0;
      for (let j = i; j < n; j++) {
        x += dims[j][0] + gx;
        if (x > W) break;
        rang = Math.max(rang, dims[j][1]);
        if (rang + gy + mini[j + 1] < mini[i]) { mini[i] = rang + gy + mini[j + 1]; suite[i] = j + 1; }
      }
    }
    if (coupures) { for (let i = suite[0]; i < n; i = suite[i]) coupures.push(i); }
    return mini[0] <= H;
  };
  const echelle = (choix) => {
    let bas = 0.05, haut = 2.0;
    for (let i = 0; i < 30; i++) { const m = (bas + haut) / 2; if (tient(m, choix)) bas = m; else haut = m; }
    return bas;
  };
  let s = 0, meilleur = null;
  for (let masque = 0; masque < (1 << blocs.length); masque++) {
    const choix = blocs.map((_, i) => (masque >> i) & 1);
    const e = echelle(choix);
    if (e > s + 1e-4) { s = e; meilleur = choix; }
  }
  const coupures = [];
  tient(s, meilleur, coupures);
  for (const i of coupures) {
    const c = document.createElement('div');
    c.className = 'coupure';
    grille.insertBefore(c, blocs[i].b);
  }
  blocs.forEach((k, i) => {
    k.vues.forEach((v, j) => { v.svg.closest('pre').style.display = j === meilleur[i] ? '' : 'none'; });
    const v = k.vues[meilleur[i]];
    v.svg.style.maxWidth = 'none';
    v.svg.setAttribute('width', (v.w * s).toFixed(1));
    v.svg.setAttribute('height', (v.h * s).toFixed(1));
    k.b.style.width = Math.max(v.w * s + k.px, k.tw).toFixed(1) + 'px';
  });
  window.__fit.push({ num: "Vue d'ensemble A3", echelle: +s.toFixed(3), corps_pt: +(15 * s * 0.75).toFixed(2),
    sens: meilleur.map((c) => (c ? 'LR' : 'TB')).join(' ') });
  document.body.setAttribute('data-ready', '1');
})().catch((err) => { window.__fit = { erreur: String(err && err.message || err) }; })
  .finally(() => fetch('/pret', { method: 'POST', body: JSON.stringify(window.__fit) }));
"""


def bloc_a3(i, titre, mermaid):
    num, nom, pieces = titre.split(" · ")
    suite = f'<span class="s">→ {i + 2}</span>' if i + 1 < len(A3_BLOCS) else ""
    source_m = re.sub(r'(\b\w+)\{"(.*?)"\}', r'\1{{"\2"}}', mermaid.strip("\n"))
    # Deux vues du même bloc ; la page garde celle qui laisse la plus grande échelle.
    vues = "".join(
        f'<pre class="mermaid">{e(source_m.replace("flowchart TB", "flowchart " + sens, 1) + chr(10) + CLASSES)}</pre>'
        for sens in ("TB", "LR"))
    return (f'<div class="bloc"><h3><span>{e(num)} · {e(nom)}</span>{suite}</h3>'
            f'<p class="p">pièces {e(pieces)}</p>{vues}</div>')


def construire_html_a3(date_doc: str) -> str:
    """La vue d'ensemble seule, sur une page A3 paysage."""
    blocs = "\n".join(bloc_a3(i, t, m) for i, (t, m) in enumerate(A3_BLOCS))
    return f"""<!doctype html>
<html lang="fr"><head><meta charset="utf-8">
<title>IRIS Encode — Arbre de décision, vue d'ensemble A3</title>
<style>{CSS}{CSS_A3}</style>
<script src="https://cdn.jsdelivr.net/npm/mermaid@10.9.1/dist/mermaid.min.js"></script>
</head><body>
<img src="/attendre" alt="" style="display:none">
<section class="page a3">
  <div class="run"><span>IRIS Encode · Arbre de décision · vue d'ensemble</span><span>Version analysée {RELEVE} · {date_doc}</span></div>
  <h2 class="action">{e(A3_TITRE)}</h2>
  <p class="sub">{e(A3_SOUS_TITRE)}</p>
  <div class="grille">
{blocs}
  </div>
  <div class="bas">
    <div class="legend">{legende()}</div>
    <p class="source"><b>Source :</b> code IRIS Encode v{RELEVE} · détail et numéros de ligne : <code>IRIS_Encode_arbre_de_decision_v{RELEVE}.pdf</code></p>
  </div>
</section>
<script>{JS_A3}</script>
</body></html>"""


# ─── Impression ───────────────────────────────────────────────────────────────

def version_du_code() -> str:
    texte = (RACINE / "version.py").read_text(encoding="utf-8")
    trouve = re.search(r'__version__\s*=\s*"([^"]+)"', texte)
    return trouve.group(1) if trouve else "?"


def navigateur() -> str | None:
    """Edge ou Chrome : IRIS_NAVIGATEUR, puis les emplacements usuels, puis le PATH."""
    impose = os.environ.get("IRIS_NAVIGATEUR")
    if impose:
        return impose if Path(impose).is_file() else None
    candidats = [
        Path(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")) / "Microsoft/Edge/Application/msedge.exe",
        Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "Microsoft/Edge/Application/msedge.exe",
        Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "Google/Chrome/Application/chrome.exe",
        Path(os.environ.get("LOCALAPPDATA", "")) / "Google/Chrome/Application/chrome.exe",
    ]
    for c in candidats:
        if c.is_file():
            return str(c)
    for nom in ("msedge", "microsoft-edge", "google-chrome", "chromium", "chromium-browser"):
        if shutil.which(nom):
            return shutil.which(nom)
    return None


def imprimer(doc: str, sortie: Path, exe: str, delai_s: int = 180) -> list | dict | None:
    """Sert `doc`, l'imprime en PDF dans `sortie`, rend ce que la page a mesuré."""
    pret = threading.Event()
    rapport: list = []

    with tempfile.TemporaryDirectory(prefix="iris_arbre_") as tmp:
        dossier = Path(tmp)
        (dossier / "doc.html").write_text(doc, encoding="utf-8")

        class Gestionnaire(SimpleHTTPRequestHandler):
            def __init__(self, *a, **k):
                super().__init__(*a, directory=str(dossier), **k)

            def log_message(self, *a):
                pass

            def do_GET(self):
                if self.path != "/attendre":
                    return super().do_GET()
                pret.wait(delai_s)
                # GIF transparent de 1×1.
                gif = bytes.fromhex("47494638396101000100800000000000ffffff21f9040100"
                                    "0000002c00000000010001000002024401003b")
                self.send_response(200)
                self.send_header("Content-Type", "image/gif")
                self.send_header("Content-Length", str(len(gif)))
                self.end_headers()
                self.wfile.write(gif)

            def do_POST(self):
                n = int(self.headers.get("Content-Length", 0))
                corps = self.rfile.read(n)
                if self.path == "/pret":
                    try:
                        rapport.append(json.loads(corps or b"null"))
                    except ValueError:
                        rapport.append({"erreur": "rapport illisible"})
                    pret.set()
                self.send_response(204)
                self.end_headers()

        serveur = ThreadingHTTPServer(("127.0.0.1", 0), Gestionnaire)
        fil = threading.Thread(target=serveur.serve_forever, daemon=True)
        fil.start()
        try:
            url = f"http://127.0.0.1:{serveur.server_address[1]}/doc.html"
            pdf_tmp = dossier / "doc.pdf"
            # Profil propre à l'outil, réutilisé : le navigateur le garde
            # ouvert un moment après l'impression, il ne peut pas être effacé.
            profil = Path(tempfile.gettempdir()) / "iris_arbre_profil"
            subprocess.run(
                [exe, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                 f"--user-data-dir={profil}", f"--print-to-pdf={pdf_tmp}", url],
                check=False, timeout=delai_s + 60,
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            # msedge.exe peut rendre la main à un processus enfant qui imprime
            # ensuite : on attend un PDF dont la taille ne bouge plus.
            limite, taille = time.monotonic() + delai_s + 60, -1
            while time.monotonic() < limite:
                actuelle = pdf_tmp.stat().st_size if pdf_tmp.is_file() else -1
                if actuelle > 0 and actuelle == taille:
                    break
                taille = actuelle
                time.sleep(1)
            else:
                raise RuntimeError("le navigateur n'a pas écrit de PDF")
            shutil.copyfile(pdf_tmp, sortie)
        finally:
            serveur.shutdown()
            serveur.server_close()
    return rapport[0] if rapport else None


def main(argv: list[str]) -> int:
    # Console cp1252 : ✓ ⚠ ✗ y deviendraient « ? » au lieu de faire planter.
    sys.stdout.reconfigure(errors="replace")
    garder_html = "--html" in argv
    exe = navigateur()
    if exe is None:
        print("Ni Edge ni Chrome trouvé : définir IRIS_NAVIGATEUR (chemin de l'exécutable).")
        return 1
    code = version_du_code()
    if code != RELEVE:
        print(f"⚠ Contenu relevé sur la version {RELEVE}, code en {code} : "
              "vérifier les pièces contre le code, puis relever RELEVE.")

    aujourd_hui = date.today()
    date_doc = f"{MOIS[aujourd_hui.month - 1].capitalize()} {aujourd_hui.year}"
    if "--a3" in argv:
        doc = construire_html_a3(date_doc)
        sortie = RACINE / f"IRIS_Encode_arbre_de_decision_A3_v{RELEVE}.pdf"
        corps_min = CORPS_MIN_A3_PT
    else:
        doc = construire_html(date_doc)
        sortie = RACINE / f"IRIS_Encode_arbre_de_decision_v{RELEVE}.pdf"
        corps_min = CORPS_MIN_PT
    if garder_html:
        sortie.with_suffix(".html").write_text(doc, encoding="utf-8")

    rapport = imprimer(doc, sortie, exe)
    if rapport is None:
        print("✗ La page n'a rien signalé : diagrammes peut-être non dessinés (réseau ?).")
        return 1
    if isinstance(rapport, dict) and "erreur" in rapport:
        print(f"✗ Rendu Mermaid en échec : {rapport['erreur']}")
        return 1
    petits = [r for r in rapport if r["corps_pt"] < corps_min]
    print(f"✓ {sortie.name} : {len(rapport)} schéma(s), corps "
          f"{min(r['corps_pt'] for r in rapport)} à {max(r['corps_pt'] for r in rapport)} pt")
    for r in petits:
        print(f"⚠ {r['num']} : {r['corps_pt']} pt, sous {corps_min} — découper ou condenser")
    return 0 if not petits else 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
