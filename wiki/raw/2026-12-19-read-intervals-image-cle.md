# Relevé : `-read_intervals` et image clé (2026-12-19)

ffprobe du `bin/`. Source : Ed, Edd n Eddy S01E25 (HEVC 2160p, image clé toutes
les 8,34 s, mkvmerge, aucune étiquette `DURATION`, sous-titres DVD) ; image et
son finissent à 677,0 s. Premier et dernier horodatage d'image ou de son lus :

- `617.024%+60` : 608,942 à 668,935
- `617.024%677.024` : 608,942 à 676,992
- `617.024%` : rien

S01E18 de la même release : fin réelle 676,2 s, mesurée 668,9 s par la première
forme. Message d'IRIS rapporté par l'utilisateur : « la sortie dure 676 s ».
