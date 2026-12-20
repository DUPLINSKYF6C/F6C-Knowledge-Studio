# Stav v0.7

book_import.py pripravuje tri režimy bez kópie dokumentu. Testy na Linuxe s PyMuPDF 1.26.6 overili syntetické PDF, EPUB, tabuľku, sken, opakovaný import a sken zdrojov. Skutočná kniha používateľa a macOS čakajú na overenie.

## Stav v0.6

Stav techník v techniques.py, :review a :rebuild. Oddelené JSON v Knowledge/Reviews, index techniques a manuály. Linux: testy starých zdrojov, verzií a explicitného schvaľovania. macOS zatiaľ neoverené.
Import JSON s odtlačkom zachováva zdroj aj metadata. Agent Reach je iba príklad pre prieskum na výslovnú požiadavku. Pôvodný nezmenený AGENTS.md dostane doplnok pri štarte. Testy na Linuxe.
Kontextové šablóny v context/ patria do hlavného priečinka používateľa. context_scan.py pracuje z koreňa Knowledge Studio. Na Linuxe testovaná inventúra, zmena zdroja, manuál, duplicity exportov a zachovanie lokálneho briefu. Test na macOS čaká.
FFmpeg používa -fps_mode vfr. Test pokračovania po chybe snímok overuje opätovné použitie prepisu aj videa. Linux FFmpeg 7.1.6, syntetické video, simulované MLX. macOS neoverené.
Iba MLX bez CPU zálohy. Explicitné odstránenie starej cache cez --remove-old-whisper. Testy na Linuxe s modelovou cache a simuláciou MLX. macOS neoverené.
Apple Silicon používa mlx-whisper 0.4.3 s modelom mlx-community/whisper-large-v3-mlx. Na Linuxe prešlo 11 testov vrátane simulácie MLX a návratu na CPU. Overiť inštaláciu na Macu, čas druhého behu a zhodu odborných výrazov. MLX má vlastný priebeh a odlišné dekódovanie oproti CPU.
Priebeh prepisu a snímok podľa časových značiek. Na Linuxe prešlo 9 testov vrátane FFmpeg a simulácie prepisu. Zobrazenie na Macu čaká na overenie.
Oprava PyAV 19 a opakovanie stiahnutého videa. Na Linuxe prešlo 8 testov vrátane FFmpeg so syntetickým zvukom a simulovaným Whisperom. Reálny prepis na Macu čaká na overenie.
Knihy spracúva books.py. Overené na Linuxe je 6 testov vrátane textového PDF, EPUB, zachovania originálu, výberu, zrušenia a importu JSON. Skutočný model large-v3 a macOS ostávajú na otestovanie. Výber je heuristický. Pre AI poznámky pozri docs/book-notes.md.

Inštalácia na plochu podľa README uchováva git v .system/scripts. Dáta sú mimo repa. Na Linuxe overené tri testy vrátane exportu s medzerou v ceste, spúšťač so simulovaným Homebrew a Pythonom. Skutočná inštalácia na macOS, YouTube a Whisper čakajú na overenie.


Vstup je jedno video. studio.py rieši URL, lokálny prepis, FFmpeg a export. Výstupom je lokálny priečinok a ZIP. Spúšťač pre macOS používa Homebrew. Videá zatiaľ nemajú vlastný index.

Overené na Linuxe s FFmpeg a vzorovým textom sú odkazy, strih v 5. sekunde, záložná snímka v 30. sekunde, HTML a ZIP. Ďalší krok je skúška na Macu s krátkym vlastným YouTube videom a rovnakým lokálnym súborom. Over sťahovanie, dostupnosť modelu, jazyk a synchronizáciu na začiatku, v strede a na konci.

## Poradie experimentov

1. Ručné titulky v pôvodnom jazyku. Ak sú úplné, vynechať Whisper. Pri nedostupnosti použiť lokálny prepis. Zachovať pôvod a možnosť vynútiť Whisper.
2. Porovnať CPU a MLX na rovnakom Macu a rovnakom modeli. Prvé stiahnutie merať zvlášť. Na 10 minútach reči merať čas, maximum RAM a chyby v 20 odborných výrazoch.
3. Na nahrávke obrazovky ručne označiť 10 zmien malých panelov. Porovnať dnešný FFmpeg s regionálnym porovnaním a odstránením duplicít. Merať zásahy do 2 sekúnd, počet JPG a MB v ZIPe. Pridať kontaktný hárok a Markdown s časovými odkazmi.
4. Až pri viacerých videách pridať SQLite FTS5 nad segmentmi. Agentovi vrátiť najprv čas a text, obrázok až na vyžiadanie.
