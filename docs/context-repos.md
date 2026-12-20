# Referenčné repozitáre

Výber podľa README upstreamov. Ide o zdroje pre vývoj. V0.1 priamo používa yt-dlp a faster-whisper. Ostatné projekty neboli nainštalované ani benchmarkované.

## Najbližšie aplikácie

| Zdroj | Čo preskúmať | Použitie vo F6C |
|---|---|---|
| [YouTube Video Artifacts Skill](https://github.com/gabrielnan/youtube-video-artifacts-skill) | Manifest, kontaktný hárok, surové titulky a ZIP | Pre agenta vytvoriť najprv malý prehľad a načítať len vybrané JPG. |
| [video-to-markdown](https://github.com/clipy-recorder/video-to-markdown) | Prepis a obrázky k dôležitým momentom v Markdown | Generovať notes.md z timeline.json bez opätovného dekódovania videa. |
| [yt-digest](https://github.com/tga-cheetung/yt-digest) | Väzby medzi závermi, ukážkami a sekundami videa | Voliteľný súhrn s odkazmi na dôkaz. Oddeliť od lokálneho prepisu. |

## Zdroje podľa úlohy

| Zdroj | Kedy ho otvoriť |
|---|---|
| [yt-dlp](https://github.com/yt-dlp/yt-dlp#subtitle-options) | Formáty, titulky a zlyhania sťahovania. Najprv skúsiť podporu existujúceho nástroja. |
| [youtube-transcript-api](https://github.com/jdepoix/youtube-transcript-api) | Porovnanie ručných a automatických titulkov podľa jazyka. |
| [faster-whisper](https://github.com/SYSTRAN/faster-whisper) | VAD, CPU int8 a dávkové spracovanie pri dostatočnej RAM. |
| [MLX Whisper](https://github.com/ml-explore/mlx-examples/tree/main/whisper) | Alternatíva pre Apple Silicon. Pred zmenou predvoleného režimu zmerať výkon. |
| [WhisperX](https://github.com/m-bain/whisperX) | Presnejšie časy slov pri problémoch so synchronizáciou. Zvážiť cenu ďalšieho modelu. |
| [PySceneDetect](https://github.com/Breakthrough/PySceneDetect) | Porovnať detektory strihov. Malé zmeny v paneloch testovať samostatne. |
| [VideoRAG](https://github.com/HKUDS/VideoRAG) | Neskoršie vyhľadávanie medzi videami. Porovnať s jednoduchým textovým indexom na rovnakých otázkach. |
