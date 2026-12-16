# Lenovo po pokusech 20 až 27

**15. prosince 2026 ve 23.34.44 SEČ** na vyhrazeném ThinkCentre M92p odpověděl samostatný obraz [pokusu 27](27-muzu-si-to-rozmyslet/README.md). Zůstal spuštěný v RAM a také nabízený místním serverem PXE. Pracovní slovo bylo vráceno na nulu. V obrazu neběží jazykový model 15C ani banka variant 17. Kód aplikace nepracuje s diskem Lenova. Během pokusů se po restartu zahazovaly rozpracované stavy v RAM.

- [Samostatný obraz](27-muzu-si-to-rozmyslet/build/change.pxe) má 52 160 B. Po návratu do klidového stavu byla nabídnutá kopie znovu přečtena a její SHA-256 byl `7c460a67efc50c8bfcfb546cf0a42a31620ac2e5b908a856340a71aad1a6844c`.
- [Závěrečný odečet](27-muzu-si-to-rozmyslet/results/readback.json) obsahuje pět odpovědí služby před zkouškou i po ní. Verze `0x27001201`, pevný popis výběrů 6 708 B, slovník jedné opravy 32 496 B, vyhrazené 32bitové slovo o 4 B, jeho hodnota 0.
- Mezi těmito odečty proběhly ještě dvě samostatné cesty na Lenovu. Po předání čísla 8 jsme postupně vybrali pozice 8 a 15. Slovo prošlo stavy 8 → 1 032 → 1 024 a výstup zůstal „was“. Po předání čísla 9 prošlo stavy 9 → 1 033 → 1 025 a poslední výstup se změnil na „had“. Poté jsme do přijímače vložili nulu.
- [Předchozí společný obraz 24 až 26](24-kdy-zmizela-minulost/build/event24.pxe) je v balíku. [Koncový odečet před výměnou](24-kdy-zmizela-minulost/results/readback.json) potvrzuje obě načtené tabulky a nulová slova. [Obraz s původním modelem pro pokus 21](21-ktery-okamzik-zmizel/build/cut.pxe) při startu vyžaduje samostatné nahrání vah podle svého [návodu](21-ktery-okamzik-zmizel/RUN.md). Původní záložní obrazy 15C a 17 zůstaly zvlášť ve složce `recovery` v pracovní složce na Mini.

Tento záznam popisuje stav při předání. Pozdější restart nebo výměna obrazu jej může změnit. K ověření dat stačí místní [kontrolní skript](overit.py), který se s Lenovem nespojuje. Živé měření má smysl jen při výhradním přístupu k laboratornímu uzlu.
