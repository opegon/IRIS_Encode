# Conception : récupérer un passage d'une vidéo YouTube (IE-218)

**Date** : 2026-12-19 · **Base** : v0.9.3.39 · **État** : approche A retenue par l'utilisateur

## Intention

Sur une vidéo YouTube, ne récupérer que la partie comprise entre un temps de
début et un temps de fin, tous deux pris dans l'adresse que donne YouTube.
Motif supposé : éviter de télécharger et d'encoder une vidéo entière pour un passage.

**Hors périmètre** : plusieurs passages d'une même vidéo, passages sur les
chaînes, coupe à l'image près.

**Échec même si tout « marche »** : des sous-titres décalés, une vidéo entière
téléchargée alors qu'un passage était demandé, un passage qui écrase la vidéo complète.

## Mesures (2026-12-19, vidéo publique `aqz-KE-bpKQ`, yt-dlp 2026.10.26)

Passage demandé : 93 à 103 s.

| Essai | Constat |
|---|---|
| `--download-sections "*93-103"`, 1080p H.264 et 2160p AV1 | Codecs conservés, 12 s en 4K. Image : 11,7 s, depuis l'image clé précédente. Son à partir de 1,663 s : il commence à l'instant demandé |
| Le même avec sous-titres intégrés | La piste garde les temps de la vidéo entière ; le fichier annonce 10 min 21 s |
| `--force-keyframes-at-cuts` | 10,0 s exactes, mais H.264 (libx264) et Vorbis ; un échec sur deux essais, cause non établie |
| Progression | 0 % puis 100 %, rien entre les deux |
| `kill()` sur yt-dlp | Le processus enfant `yt-dlp.exe` et `ffmpeg.exe` survivent ; le tube ne se ferme pas ; le `.part` reste |

Le dernier constat vaut aussi pour la vidéo entière : `yt-dlp.exe` y a le même
processus enfant. `Échap` n'arrête donc pas vraiment un téléchargement.

## Approches

- **A. Sans réencodage (retenue)** : image et son d'origine ; le début recule
  jusqu'à l'image clé précédente, sans son pendant cet écart.
- **B. Coupe exacte par yt-dlp** : une génération de perte avant l'encodage
  d'IRIS, audio en Vorbis, échec rencontré.
- **C. A, puis coupe exacte à l'encodage** : le meilleur résultat, mais touche
  au moteur d'encodage. Possible plus tard, par-dessus A.

## Comportement

- Un second champ, « Fin (facultatif) », sous l'adresse. Il accepte une adresse
  YouTube portant un temps, ou un temps saisi (`1:43`, `1:02:03`, `103`).
- Le début est le temps de la première adresse ; sans temps, 0.
- Fin vide : vidéo entière, même si l'adresse porte un temps.
- Une ligne montre le passage : `Passage : 1:33 → 1:43 (10 s)`.
- Refus, avec un message : temps illisible, adresse sans temps, adresse d'une
  autre vidéo, fin inférieure ou égale au début, fin au-delà de la durée.
- Nom : `<titre> [<id>] [1m33s-1m43s].mkv`.
- Sous-titres choisis : coupés au passage et recalés sur le fichier produit.
  Une piste sans réplique dans le passage n'est pas ajoutée.
- Pendant le téléchargement d'un passage : barre indéterminée, sans pourcentage.
- `Échap` arrête yt-dlp **et ses enfants**, puis retire les morceaux.
- Adresse de chaîne : comportement inchangé, le champ Fin est ignoré.

## Laissé à la réalisation

Décalage des sous-titres : `écart = début du son − début de l'image` dans le
fichier produit (ffprobe, premier paquet). Une réplique passe de `t` à
`t − début + écart`.
