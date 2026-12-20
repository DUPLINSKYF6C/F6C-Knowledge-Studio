# Knowledge Studio · 0.6

Lokálny prepis videa a obrazové poznámky pre Mac. Bez GPT API.

## Inštalácia na plochu

Potrebuješ Homebrew a prístup k súkromnému repozitáru. Na prvú inštaláciu v Termináli spusti

```bash
git clone https://github.com/DUPLINSKYF6C/F6C-Knowledge-Studio.git "$HOME/Desktop/Knowledge Studio/.system/scripts" &&
bash "$HOME/Desktop/Knowledge Studio/.system/scripts/Start.command"
```

Ďalšie spustenia stačí otvoriť Start.command na ploche v Knowledge Studio. Pre aktualizáciu použi git -C "$HOME/Desktop/Knowledge Studio/.system/scripts" pull --ff-only a spusti znova.

Homebrew doplní Python 3.12, FFmpeg a Deno do svojho prostredia. Skrytý priečinok .system obsahuje scripts (git), .venv (Python knižnice), models/mlx (large-v3, približne 3,08 GB od prvého prepisu), cache a temp. Priečinky logs a config sú pripravené pre ďalší vývoj. Pôvodné dáta v ~/F6C-Knowledge zostanú na mieste.

Vlož odkaz na jedno video alebo úplnú cestu k lokálnemu súboru. Použi materiál, ktorý smieš spracovať. Ak YouTube odmietne prístup, použi vlastný súbor.

- Library/YouTube a Library/Videos obsahujú HTML, prepis, časovú os a snímky.
- Library/Documents, Library/Notes a Skills sú pripravené na neskoršie použitie.
- Exports obsahuje ZIP bez originálu. Pred zdieľaním skontroluj citlivé údaje.

Video z YouTube je dočasné. Lokálny originál sa nemení. Spracúva sa celé video od začiatku aj pri odkaze s časom. Whisper automaticky rozpoznáva jazyk. Prepis môže obsahovať chyby. Snímky sa vyberajú pri výraznom strihu po minimálne 4 sekundách alebo približne každých 25 sekúnd. Jemné zmeny nastavení môžu chýbať. Segmenty patria k snímke podľa začiatku reči.

## Vývoj

[Stav a ďalšie experimenty](PROJECT.md) · [Pokyny pre agentov](AGENTS.md) · [Referenčné repozitáre](docs/context-repos.md)

Spusti `python3 -m unittest -v` s FFmpeg v PATH. Testy používajú syntetické video a vzorový text bez siete a bez modelu.

## Knihy a poznámky

Pretiahni do Terminálu po výzve jedno textové PDF alebo EPUB bez DRM. Originál môžeš držať kdekoľvek, napríklad v Library/Books. Čítanie cez PyMuPDF nevyžaduje Whisper. Strany bez textovej vrstvy potrebujú samostatné OCR. Pri EPUB ide o orientačné poradie vo vykreslenom oddiele.

Aplikácia hľadá v rôznych častiach knihy vety s opakujúcimi sa výrazmi. Ponúkne až 12 krátkych úryvkov v pôvodnom jazyku. Ide o výber viet bez kontroly pravdivosti. Návrhy sa zobrazia v histórii okna Terminálu. Uveď čísla (napr. 2,4), kategóriu a tagy. Enter pri výbere viet import zruší. Úplný text sa neserializuje a pôvodný súbor sa nemení.

Pre AI spracovanie môžeš knihu, ktorú smieš zdieľať, vložiť do chatu s pokynom z docs/book-notes.md a potom pretiahnuť výsledný JSON do aplikácie. Lokálna aplikácia sama nič z knihy do chatu neposiela.

Knowledge/{General,Blender,Photoshop}/book-*.json sú zdrojové záznamy. Všeobecné témy rozlišuj tagmi. Identický import sa neduplikuje. Pri odlišnom výbere vznikne ďalší záznam. Manuals/*.generated.md a .system/database/books.sqlite sú odvodené súbory. Neupravuj ich ručne. Po úpravách zdrojových záznamov zadaj :rebuild. Skill sa automaticky nevytvára.

Na natívnom Apple Silicon je predvolený MLX Whisper Large v3 FP16 (GPU). Prvý prepis stiahne samostatné váhy do .system/models/mlx (3,08 GB). MLX zobrazuje vlastný priebeh podľa rámcov po načítaní modelu. Čas MLX zahŕňa načítanie, čas úlohy aj sťahovanie a export. Výstup ostáva v pôvodnom jazyku. Pri chybe MLX sa prepis zastaví. Po dokončení rozbehnutých úloh môžeš jednorazovo odstrániť starý CPU model a balíky faster-whisper a ctranslate2 z prostredia aplikácie cez `bash "$HOME/Desktop/Knowledge Studio/.system/scripts/Start.command" --remove-old-whisper`.

## Opakovanie po chybe

Po úspešnom stiahnutí čaká video v .system/cache/retry až do úspešného exportu. Ak spracovanie zlyhá, zopakuj rovnaký odkaz. Pri zrušenej úlohe môžeš ručne odstrániť dvojicu .video a .txt pre dané ID. Nespúšťaj rovnaké video súčasne dvakrát. Spúšťač v .system/scripts prijíma aj URL ako argument v úvodzovkách.

Od v0.4.2 sa hotový prepis uloží pred výberom snímok do .system/cache/transcripts. Pri zlyhaní výberu alebo exportu spusti rovnaký odkaz alebo nezmenený súbor znova. Po úspešnom exporte sa dočasný prepis odstráni. Staršie neuložené prepisy nemožno obnoviť.

## Kontext pre lokálneho AI agenta

Pri štarte z .system/scripts sa do hlavného priečinka pridajú AGENTS.md a BRIEF.md. Existujúce súbory ostanú zachované. Aktuálne šablóny sú v context/. Agentovi s prístupom k hlavnému priečinku zadaj „Prečítaj AGENTS.md a BRIEF.md a spracuj nové materiály.“ Výber významných poznatkov vyžaduje agenta. Samotný sken je lokálny a iba číta súbory. Staršie záznamy bez odtlačku vyžadujú prvé ručné porovnanie. Knihy otvorené mimo Library sa nekopírujú.

## 0.6 · Hodnotenie jednotlivých techník

Otvor Start.command a namiesto odkazu zadaj `:review`. Vyber číslo poznámky a zadaj názov nového stavu. Enter bez výberu ukončí kontrolu. Každé spustenie spracuje jednu zmenu a obnoví manuály aj SQLite.

- **Extracted** je predvolený stav aj pre staršie poznámky bez hodnotenia.
- **Reviewed** znamená obsahovú kontrolu. Zadaj náročnosť easy, medium alebo hard, verziu, automatizovateľnosť a súvisiace techniky. Neznámu hodnotu môžeš vynechať.
- **Tested** vyžaduje zápis výsledku praktického testu. Uloží sa verzia a dátum. Neúspešný test zapíš pri Rejected.
- **Approved** je samostatné rozhodnutie po teste. Vyžaduje potvrdenie SCHVALUJEM.
- **Rejected** a **Deprecated** vyžadujú dôvod. Cez Reviewed sa môžeš vrátiť k novému testu. Aj Approved možno vrátiť na kontrolu alebo vyradiť.

Príklad: skontroluj maskovanie vlasov, označ Reviewed, otestuj na vzorke a cez :review zapíš Tested s výsledkom. Až po vizuálnej kontrole rozhodni o Approved.

Zdrojové book-*.json zostanú nedotknuté. Knowledge/Reviews/<id>.json sa vytvorí pri prvej zmene. Zálohuj aj tento priečinok. ID je odvodené z kategórie, názvu zdrojového súboru, umiestnenia a textu poznámky. Presun alebo zmena obsahu preto vracia techniku do Extracted. Poradie v zozname nie je súčasťou ID. Pri zmene verzie sa last_verified vynuluje, história zostane.

Príkaz :rebuild obnoví manuály a tabuľku techniques. Pôvodná tabuľka notes ostáva kompatibilná. Vlastné úpravy AGENTS.md ostanú zachované, pri vlastnej verzii si môžeš doplniť pokyny z context/reviews.md. Aktualizácia nezavádza spojenie s inými aplikáciami.
