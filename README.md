# F6C Knowledge Studio · 0.1

Lokálny prepis videa a obrazové poznámky pre Mac. Bez GPT API.

## Prvé spustenie

1. Rozbaľ ZIP do samostatného priečinka. Potrebuješ Homebrew (https://brew.sh), internet a miesto na video, knižnice a model. V Termináli v tomto priečinku spusti `bash Start.command` alebo otvor Start.command dvojklikom.
2. Skript cez Homebrew doplní chýbajúci Python 3.12, FFmpeg a Deno. Python balíky uloží do .venv. Prvý prepis stiahne model Whisper small do lokálnej cache.
3. Vlož URL jedného dostupného videa alebo úplnú cestu k lokálnemu súboru a stlač Enter. Použi materiál, ktorý smieš stiahnuť a spracovať. Ak YouTube odmietne prístup, použi vlastný súbor. Pre aktualizáciu sťahovania spusti `.venv/bin/python -m pip install -U 'yt-dlp[default]'`.
4. Po dokončení sa otvorí index.html. V priečinku ~/F6C-Knowledge nájdeš aj ZIP s HTML, transcript.txt, timeline.json a JPG. Kliknutím zväčšíš snímku, čas pod ňou otvorí miesto na YouTube. Pred zdieľaním skontroluj citlivé údaje.

Video z YouTube je dočasné. Lokálny originál sa nemení. Spracúva sa celé video od začiatku aj pri odkaze s časom. Whisper na CPU automaticky rozpoznáva jazyk. Prepis môže obsahovať chyby. Snímky sa vyberajú pri výraznom strihu po minimálne 4 sekundách alebo približne každých 25 sekúnd. Jemné zmeny nastavení môžu chýbať. Segmenty patria k snímke podľa začiatku reči.

## Vývoj

[Stav a ďalšie experimenty](PROJECT.md) · [Pokyny pre agentov](AGENTS.md) · [Referenčné repozitáre](docs/context-repos.md)

Spusti `python3 -m unittest -v` s FFmpeg v PATH. Testy používajú syntetické video a vzorový text bez siete a bez modelu.
