# Knowledge Studio · 0.2

Lokálny prepis videa a obrazové poznámky pre Mac. Bez GPT API.

## Inštalácia na plochu

Potrebuješ Homebrew a prístup k súkromnému repozitáru. Na prvú inštaláciu v Termináli spusti

```bash
git clone https://github.com/DUPLINSKYF6C/F6C-Knowledge-Studio.git "$HOME/Desktop/Knowledge Studio/.system/scripts" &&
bash "$HOME/Desktop/Knowledge Studio/.system/scripts/Start.command"
```

Ďalšie spustenia stačí otvoriť Start.command na ploche v Knowledge Studio. Pre aktualizáciu použi git -C "$HOME/Desktop/Knowledge Studio/.system/scripts" pull --ff-only a spusti znova.

Homebrew doplní Python 3.12, FFmpeg a Deno do svojho prostredia. Skrytý priečinok .system obsahuje scripts (git), .venv (Python knižnice), models/whisper (model small od prvého prepisu), cache a temp. Priečinky logs, config a database sú pripravené pre ďalší vývoj. Pôvodné dáta v ~/F6C-Knowledge zostanú na mieste.

Vlož odkaz na jedno video alebo úplnú cestu k lokálnemu súboru. Použi materiál, ktorý smieš spracovať. Ak YouTube odmietne prístup, použi vlastný súbor.

- Library/YouTube a Library/Videos obsahujú HTML, prepis, časovú os a snímky.
- Library/Documents, Library/Notes a Skills sú pripravené na neskoršie použitie.
- Exports obsahuje ZIP bez originálu. Pred zdieľaním skontroluj citlivé údaje.

Video z YouTube je dočasné. Lokálny originál sa nemení. Spracúva sa celé video od začiatku aj pri odkaze s časom. Whisper na CPU automaticky rozpoznáva jazyk. Prepis môže obsahovať chyby. Snímky sa vyberajú pri výraznom strihu po minimálne 4 sekundách alebo približne každých 25 sekúnd. Jemné zmeny nastavení môžu chýbať. Segmenty patria k snímke podľa začiatku reči.

## Vývoj

[Stav a ďalšie experimenty](PROJECT.md) · [Pokyny pre agentov](AGENTS.md) · [Referenčné repozitáre](docs/context-repos.md)

Spusti `python3 -m unittest -v` s FFmpeg v PATH. Testy používajú syntetické video a vzorový text bez siete a bez modelu.
