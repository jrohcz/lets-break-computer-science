# Experiment 15: Zero-OS x86-64 AVX AI & Gigabit Ethernet Compute Node (Lenovo M92p)

Třetí fyzická architektura v repozitáři (po `ESP8266EX` a `ESP32-C3`): 14 let starý 64bitový x86-64 desktop **Lenovo ThinkCentre M92p Tiny** nabootovaný po Ethernetu (PXE) do 64bitového Long Mode **bez operačního systému, bez Linuxu, bez Dockeru, bez TCP/IP stacku a s vypnutými přerušeními (`cli`)**.

Experiment navazuje přímo na teorii blokového kódování v `05-from-physics/geometry/radix` (`codex/atg-radix`, 5 tritů v 1 bajtu: `3^5 = 243 ≤ 256`) a spojuje ji s přímým hardwarovým měřením energie v pikojoulech přes Intel `RAPL` MSR (`0x611` Package, `0x639` Core PP0), vlastním DMA ovladačem gigabitové síťovky **Intel 82579LM** (`PCI 00:19.0`) a v **15C** se skutečným natrénovaným **BitNet b1.58** jazykovým modelem běžícím ze 100 % uvnitř `3 MiB` L3 cache přes `838 tok/s` po Gigabit Ethernetu.

---

## Hardwarová sestava a metodika

- **Cílový stroj:** Lenovo ThinkCentre M92p Tiny, **Intel Core i5-3470T** (Ivy Bridge, 1 jádro @ `2 900 MHz`, AVX1, bez AVX2/FMA, `3 MiB` L3 cache), `4 GiB` DDR3 (`1333 MHz`), Intel 82579LM Gigabit Ethernet (`8086:1502`, `BAR0 = 0xF7C00000`).
- **Řídicí host:** Mac mini napojený přímým 1GbE kabelem (`en0`, `10.92.0.1` ↔ Intel AMT `10.92.0.2` / Zero-OS PXE IP `10.92.0.10`).
- **Boot & telemetrie:** 100 % RAM-only PXE boot bez zásahu do disku; sériový výstup přes Intel AMT Serial-over-LAN (`PCI 00:16.3`).
- **Trampoline (`payloads/boot64_avx.s`, 1 024 B):** přepíná z 16bitového Real Mode do 64bitového Long Mode, mapuje `4 GiB` 1:1 přes 2MiB huge pages (tabulky stránek na `0x40000..0x45FFF`, limit obrazu `230 400 B`), povoluje SSE + AVX (`CR4.OSXSAVE`, `XCR0 = 0x07`) a skáče na `kmain` na `0x8000`.

---

## Experiment 15A — Zero-OS AVX AI + `atg-radix` + RAPL rentgen (`zero_os_ai.c`)

- **Velikost celé binárky:** `38 128 B` (`1 024 B` trampoline + `37 104 B` C payload)
- **Syrový výpis z křemíku:** [`results/exp1_zero_os_ai.txt`](results/exp1_zero_os_ai.txt)

### 1. Fyzická paměťová zeď (`TEST A`, 256bit AVX sekvenční čtení + RAPL)
| Úroveň | Velikost | Propustnost | PKG příkon | Energie / bajt (PKG) | Energie / bajt (Core) |
|---|---:|---:|---:|---:|---:|
| L1D | 16 KiB | `91,42 GB/s` (98,5 % stropu 32 B/takt) | `9,79 W` | `107,07 pJ/B` | `82,90 pJ/B` |
| L2 | 128 KiB | `33,57 GB/s` | `10,02 W` | `298,70 pJ/B` | `235,72 pJ/B` |
| L3 | 1,5 MiB | `27,13 GB/s` | `10,45 W` | `385,21 pJ/B` | `306,85 pJ/B` |
| DDR3 | 64 MiB | `16,19 GB/s` | `12,33 W` | `761,74 pJ/B` (7,1× vs L1D) | `495,05 pJ/B` |

### 2. GEMV souboj: `FP32` vs `Ternary 2b` vs `atg-radix` 5 tritů/bajt (`TEST B`, všechna jádra `err = 0`)
U `atg-radix` je 5 ternárních vah `{-1, 0, +1}` sbaleno do jediného bajtu (`3^5 = 243 ≤ 256`, 99,1 % využití bajtu). Pro pětici vstupních aktivací se předpočítá 243prvková L1 tabulka součtů — vnitřní smyčka neprovádí **žádné násobení ani bitové rozbalování**, jen lookup + sčítání.

**`2048 × 2048` (4,19M vah, `L3 = 3 072 KiB`):**
- Čistý Python na moderním Apple Silicon Macu mini (referenční baseline): `124 683 µs` (`0,034 GMAC/s`)
- M92p `FP32` Scalar (`16 384 KiB`, DDR3): `4 660,87 µs` | `0,89 GMAC/s` | `10 077,65 pJ/MAC`
- M92p `FP32` AVX-256 (`16 384 KiB`, DDR3): `1 097,95 µs` | `3,82 GMAC/s` | `3 161,97 pJ/MAC` (`4 × 761,74 pJ = 3 047 pJ` padne jen na samotný přesun z DDR3!)
- M92p Ternary 2b AVX (`1 024 KiB`, L3): `1 087,41 µs` | `3,85 GMAC/s` | `2 320,42 pJ/MAC` *(bez AVX2 naráží na rozbalování po prvcích)*
- **M92p `atg-radix` 5 tritů/bajt (`824 KiB`, L3):** **`398,84 µs`** | **`10,51 GMAC/s`** | **`913,98 pJ/MAC`** (`3,83 mJ/op`, `err = 0`) — **2,75× rychlejší a 3,46× úspornější než AVX FP32** (a **313× rychlejší** než čistý Python na moderním Apple Siliconu).

**`4096 × 2048` (8,38M vah):**
- `FP32` AVX-256 (`32 768 KiB`, DDR3): `2 231,16 µs` | `3,75 GMAC/s` | `3 208,09 pJ/MAC`
- **`atg-radix` 5t/B (`1 648 KiB`, L3):** **`783,80 µs`** | **`10,70 GMAC/s`** | **`913,95 pJ/MAC`** (**2,85× rychlejší**, **3,51× méně energie**, `err = 0`).

### 3. Peak compute a 4vrstvý 10,49M Transformer (`TEST C` & `TEST D`)
- **Peak 512×512 AVX GEMM (`TEST C`, 1 jádro):** `21,72 GFLOPS` (`7,49 FLOP/takt @ 2 900 MHz`), `10,51 W`, `483,81 pJ/FLOP`.
- **4vrstvý Transformer (`d = 512, d_ff = 1536`, `10,49M` parametrů) × 200 tokenů (`TEST D`):**
  - `FP32` AVX-256 (`40 960 KiB`, DDR3): `357,15 tok/s` | `33,601 mJ/tok` (`12,00 W`) | `med = 2 807 µs`, `max = 2 820 µs`.
  - **`atg-radix` 5t/B (`2 072 KiB` — celý model sedí v 3 MiB L3!):** **`837,39 tok/s`** (2,34×) | **`11,470 mJ/tok`** (2,93× méně, Core `8,936 mJ/tok`, `9,60 W`) | steady-state `med = 1 199 µs`, `p99 = 1 201 µs`, `max = 1 202 µs` (**rozptyl 3 µs = 0,25 %** přes 200 tokenů; `min = 1 129 µs` je první token s prázdnou KV-cache).

---

## Experiment 15B — „Datacentrum bez OS“: Intel 82579LM Gigabit Ethernet Compute Node (`zero_os_node.c`)

- **Velikost celého síťového serveru:** `25 284 B` (`1 024 B` trampoline + `24 260 B` C payload: ovladač 82579LM + ARP + UDP:9292 + `2048×2048` GEMV + `10,49M` Transformer + RAPL)
- **Syrové výpisy z křemíku:** [`results/exp2_zero_os_node.txt`](results/exp2_zero_os_node.txt) a SOL boot log [`results/exp2_sol_boot.txt`](results/exp2_sol_boot.txt)

### Hardwarové záchyty Intel 82579LM při souběhu se živým Intel ME / AMT
1. **RX posun o 1 slot po PXE:** PXE UNDI ROM po stažení obrazu vypne `RCTL.EN`, ale v interní on-chip RX descriptor FIFO nechá 1 prefetchovaný deskriptor. Prostý přepis `RDBAL`/`RDH=0` bez resetu pak způsobí, že DMA zapisuje data paketu `N` do `buf[N-1]` a status do `desc[N]`. Řešení: čistý **host-only MAC reset** (`CTRL.RST` bit 26 **bez** `PHY_RST` bit 31, po získání `EXTCNF_CTRL.SWFLAG` a PCI config read bariéře dle errat 82579, bez okamžitého MMIO flushe, pauza `25 ms`, pak opět `DRV_LOAD` + `SLU`). Intel AMT na `10.92.0.2:16992/16994` tím zůstane 100 % živé.
2. **TX DMA stall na 82579LM:** Vyžaduje zrcadlení `TXDCTL(0) == TXDCTL(1) = 0x01410000` (`GRAN=1, COUNT_DESC=1, WTHRESH=1`, bez prefetche), nastavení `TARC0 = 0x00200403` + `TARC1 |= 1` **před** `TCTL = 0x3103F0FA`, `KABGTXD |= 0x00050000` a čekání na PCIm2PCI arbiter (`0x05B54 & 0x01000000 == 0`) před zápisem `TDT` kvůli sdílení s Intel ME.

### Živá měření přes Gigabit Ethernet (`10.92.0.1` Mac mini Python ↔ `10.92.0.10:9292` Zero-OS M92p)
- **1. Raw Ethernet PING (200× RPC):**
  - End-to-end RTT: `min = 124,0 µs` | `med = 181,8 µs` | `p99 = 242,5 µs` | `max = 243,0 µs`
  - Samotné zpracování na Zero-OS M92p: **`min = 0,4 µs` | `med = 0,5 µs` | `p99 = 0,5 µs`** (přes 93 % RTT a prakticky všechen jitter pálí macOS UDP socket + Python na straně klienta).
- **2. `2048 × 2048` `atg-radix` GEMV přes Ethernet (100× RPC):**
  - End-to-end RTT: `min = 508,1 µs` | `med = 542,0 µs` | `p99 = 672,8 µs` (M92p compute `med = 406,2 µs`, wire + macOS `min = 98,2 µs`)
  - Udržitelná síťová propustnost: **`1 820,0 RPC/s` (`7,63 GMAC/s` po drátě)** | RAPL **`4,03 mJ/RPC`** (Core `3,09 mJ/RPC`).
- **3. `10,49M` 4vrstvý `atg-radix` Transformer přes Ethernet (100 autoregresivních tokenů, každý token = celý síťový round-trip):**
  - End-to-end RTT: `min = 1 263,3 µs` | `med = 1 391,2 µs` | `p99 = 1 456,7 µs` | `max = 1 456,7 µs`
  - M92p bare-metal compute: `med = 1 194,3 µs` (DMA síťovky vůbec nevypláchlo 2 072 KiB vah z 3 MiB L3 — offline Exp 15A měl `1 199 µs`)
  - **End-to-end generování po drátě:** **`724,36 tok/s`** | RAPL **`10,99 mJ/tok`** (Core `8,46 mJ/tok`).

---

## Experiment 15C — Skutečný natrénovaný BitNet b1.58 LLM v 3 MiB L3 cache (`zero_os_llm.c`)

Experiment 15C přímo uzavírá bod 1 red-team auditu: místo syntetických vah z 15A/15B běží na holém křemíku M92p **skutečný, od nuly natrénovaný 7,88M BitNet b1.58 (`W1.58A32`) jazykový model**, jehož kompletní komprimované váhy se vejdou do **`2,16 MiB` (`2 267 088 B`)** — tedy celé přímo dovnitř `3 MiB` L3 cache procesoru i5-3470T.

- **Velikost celého LLM serveru:** **`38 552 B`** (`1 024 B` trampoline + `37 528 B` C payload — ovladač 82579LM + ARP + UDP:9292 + CRC32 + L3 repacking + kompletní Transformer inference s RoPE, GQA, SubLN, ReLU², AVX1 `int8` tied `lm_head`, přesným `fast_expf` bez `libm`, RDTSC a RAPL)
- **Zdrojové soubory a model:** [`payloads/zero_os_llm.c`](payloads/zero_os_llm.c), [`scripts/train_m92p_bitnet.py`](scripts/train_m92p_bitnet.py), [`scripts/m92p_llm_client.py`](scripts/m92p_llm_client.py), [`model/m92p_bitnet_v1.bin`](model/m92p_bitnet_v1.bin) (`2,16 MiB`), [`model/tokenizer.json`](model/tokenizer.json), [`model/golden_eval.json`](model/golden_eval.json), [`model/train_meta.json`](model/train_meta.json)
- **Syrový výpis z živého křemíku:** [`results/exp3_zero_os_real_bitnet_llm.txt`](results/exp3_zero_os_real_bitnet_llm.txt)

### Architektura `M92P_BITNET_V1` a trénink
- **Konfigurace:** `6` vrstev, `d_model = 384`, `d_ff = 1024` (`ReLU²`), GQA `6` Q hlav / `2` KV hlavy (`head_dim = 64`), `SubLN` (`RMSNorm`, `ε = 1e-5`), `RoPE` (`θ = 10 000`), `max_seq_len = 256`, vlastní `2 048`-tokenový ByteLevel BPE tokenizer, sdílené per-row `int8` QAT embedding / `lm_head`.
- **Parametry a paměť:** `7 877 760` parametrů celkem (`7 077 888` ternárních v `atg-radix` 5 tritů/bajt + `786 432` sdílených `int8` embedding/`lm_head` + `13 440` `FP32` vah norem a škál). Exportovaný soubor `model/m92p_bitnet_v1.bin` má přesně **`2 267 088 B` (`2 213,95 KiB`, IEEE `CRC32 = 0x2a9820a4`)**.
- **Trénink (`scripts/train_m92p_bitnet.py`):** `12 000` kroků (`393,2M` tokenů z `roneneldan/TinyStories`, `bs = 128`, `seq = 256`) na NVIDIA RTX 4090 za **`359,9 s`** (~6 minut) → finální **`val_loss = 1,5704` (`perplexity = 4,81`)**.

### Živá verifikace na Lenovo M92p přes Gigabit Ethernet (`10.92.0.1` ↔ `10.92.0.10:9292`)
- **Nahrání vah po surovém UDP (`OP_LOAD_CHUNK=10` + `OP_LOAD_COMMIT=11`):**
  - `2 267 088 B` v `2 214` chuncích za `502,5 ms` (`36,1 Mbps`) + ověření IEEE `CRC32 = 0x2a9820a4` a přebalení všech 36 ternárních matic do L3-optimálního layoutu `[ng4, M, 4]` za **`22,38 ms`** → celkem **`525,2 ms`** od studeného startu k připravenému LLM serveru.
- **Bitová věrnost proti referenčnímu PyTorch/NumPy výstupu (`model/golden_eval.json`):**
  - **5 / 5 příběhů = `593 / 593` tokenů 100 % EXACT TOKEN-FOR-TOKEN MATCH** bez jediné odchylky (vlastní bare-metal `fast_expf`, `rsqrt`, `RoPE` a `atg-radix` LUT bez `libm`).
- **Propustnost a spotřeba (streaming `OP_LLM_BURST=15` po Gigabit Ethernetu):**
  - Průměr přes 5 golden příběhů: **`838,7 tok/s` po drátě** (`CPU 845,0–853,3 tok/s`, **`1,17–1,18 ms/tok`**) | RAPL **`11,45 mJ/tok`** Package (Core **`8,71–8,77 mJ/tok`**, tj. ~`9,6 W`).
  - Živý vlastní prompt (`"Once upon a time, a little girl named Alice found a glowing blue star."`, kódovaný bez externích knihoven čistým Python BPE encoderem přímo z `model/tokenizer.json`): `140` tokenů za `171,0 ms` = **`818,5 tok/s` po drátě** (`826,7 tok/s` CPU) | RAPL **`11,74 mJ/tok`**.

Ukázka syrového výstupu generovaného živě na holém i5-3470T bez OS:
> *Once upon a time, a little girl named Alice found a glowing blue star. She was so excited and wanted to show it to her friends. She ran to her house and asked her mom if she could keep it.*
> *"Mom, can I keep it?" Alice asked.*
> *"Yes, you can keep it," her mom said.*
> *Alice was so happy that she put the glowing blue star on her head. She ran outside to show it to her friends.*

---

## Poctivé hranice a otevřené body (red-team poznámky)

1. **Syntetické váhy z 15A/15B (VYŘEŠENO v 15C):** Původní náhodné váhy s pevným bodem `[61, 61, ...]` byly v **15C** nahrazeny reálným natrénovaným BitNet b1.58 modelem (`val_loss = 1,5704`, `ppl = 4,81`) se streamingem tokenů po UDP (`OP_LLM_BURST=15`) a 100 % přesnou token-za-tokenem shodou `593/593` proti PyTorch/NumPy. Jde ale stále o malý doménový model (`7,88M` parametrů na TinyStories, kontext `256` tokenů) — ne o obecného asistenta.
2. **RAPL kvantizace u pingu (`avg PKG = 0.0 uJ/RPC`) a účet za spin-poll:** Krok RAPL na Ivy Bridge je `2^-16 J = 15,26 µJ` s periodou aktualizace ~1 ms, takže okno `0,5 µs` typicky zachytí `0` tiků. Navíc se nepočítá klidová spotřeba spin-poll smyčky (`pause` při `2,9 GHz`, `~8–9 W`) během čekání na klienta. Řešení do další verze: dávkový odečet RAPL přes celý běh + otestovat `MONITOR`/`MWAIT` nad RX deskriptorem v ring-0 s `cli`.
3. **Oddělení přínosu `atg-radix` vs `Zero-OS` a test mimo L3:** Zatím chybí párový kontrolní běh identického kódu pod Linuxem (`taskset -c 0`) na stejném i5-3470T (který oddělí zrychlení z komprese od minimálního tail-jitteru z absence OS) a test matice větší než `3 MiB` L3.
4. **Bezpečnost Rung 3:** `zero_os_node.c` i `zero_os_llm.c` jsou zatím nešifrované UDP dataplane důkazy na přímém kabelu. Pro plné uzavření Rung 3 chybí hardwarová `AES-NI` autentizace rámců + formální ověření parseru paketů (podobně jako `08` + `12`).

---

## Reprodukce buildu a spuštění

Build všech tří Zero-OS obrazů (bez potřeby M92p):

```bash
python3 scripts/build_x64_avx.py payloads/zero_os_ai.c /tmp/exp15a_ai.pxe
python3 scripts/build_x64_avx.py payloads/zero_os_node.c /tmp/exp15b_node.pxe
python3 scripts/build_x64_avx.py payloads/zero_os_llm.c /tmp/exp15c_llm.pxe
```

Po nabootování `/tmp/exp15b_node.pxe` na M92p přes PXE:

```bash
python3 scripts/m92p_client.py --keep-alive
```

Po nabootování `/tmp/exp15c_llm.pxe` na M92p přes PXE (nahraje `model/m92p_bitnet_v1.bin` po UDP, ověří CRC32 a 5/5 golden příběhů; bez externích Python balíčků):

```bash
python3 scripts/m92p_llm_client.py --verify-golden
python3 scripts/m92p_llm_client.py --skip-load --prompt "Once upon a time, a little girl named Alice found a glowing blue star." --max-new 140
```

Volitelné přetrénování modelu od nuly na CUDA GPU (`PyTorch` + `datasets` + `tokenizers`):

```bash
OUT_DIR=./m92p_out python3 scripts/train_m92p_bitnet.py
```
