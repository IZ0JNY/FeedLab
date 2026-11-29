# Axial Corrugated a basso rumore per Andrew / Channel Master 243 (24.048 e 47.088 GHz), 29 novembre 2026

## La parabola

Channel Master / Andrew / Skyware Type 243 (catalogo `feedlab/dishes.py`): **offset**, 2460 × 2664 mm, apertura 2.4 m,
f/D 0.6 del costruttore (convenzione offset), focale 1440 mm ricavata dal manuale (bordo inclinato 22.62°, bordo
inferiore sull'asse; la focale non è pubblicata: misurare la profondità per conferma). Dal fuoco il riflettore si vede
sotto **79.6° pieni (±39.8°)**, cioè **f/D equivalente 0.69**.

Richiesta: feed "silenzioso", cioè sotto-illuminato. Progettato per **f/D equivalente 0.75** (stesso rapporto del
passaggio 0.6 → 0.65 richiesto, applicato allo 0.69 vero). Progettare a 0.65 avrebbe sovra-illuminato la 243.

## Metodo

- Famiglia `axial_corrugated` (8 slot assiali, OE2IGL/CT1DMK), 8 parametri in λ, Nelder-Mead 130 run sulla mesh
  cilindrica λ/24 a 24.048 GHz, FOM = η media ±2 % a f/D 0.75, offset (nessun blocking), S11 < −20 dB.
  Partenza: ottimo f/D 0.6 (`axial_corrugated_fD0.60_best.json`), 75.3 % a f/D 0.75 → **82.4 %**.
- Conferma a **λ/80** sulla mesh cilindrica, ogni banda con la sua geometria (pareti ≥ 1 mm, guida d'ingresso 1 λ,
  flangia), simulata scalata a 10.368 GHz (vedi sotto).
- Risultati sulla 243 (η, spillover, T antenna, G/T) con le stesse formule di FeedLab: elevazione 30°, rugosità
  0.1 mm rms, alluminio, NF 1 dB a 24 GHz e 3 dB a 47 GHz, perdita di linea 0.1 dB.

## Risultati (λ/80)

| | 24.048 GHz | 47.088 GHz |
|---|---|---|
| η feed su f/D 0.75 (progetto), media ±2 % | 81.3 % | 81.4 % |
| η feed sulla 243 (f/D 0.69), media ±2 % | **81.6 %** | **81.5 %** |
| Spillover sulla 243 | 92.3 % | 92.4 % |
| Taper / illuminazione | 89.2 % | 89.0 % |
| Taper al bordo | 10.6 dB | 10.7 dB |
| S11 max ±2 % | **−21.9 dB** | **−20.8 dB** |
| η totale FeedLab (con rugosità e perdite) | 79.1 % | 76.7 % |
| Guadagno | 54.6 dBi | 60.3 dBi |
| T antenna (30° el.) | **41.7 K** | 41.3 K |
| G/T | 33.7 dB/K | 35.0 dB/K |

### Confronto: corrugato ottimizzato f/D 0.6 sulla stessa 243 (24.048 GHz, λ/80)

| | Nuovo, f/D 0.75 | Corrugato ott. f/D 0.6 |
|---|---|---|
| η totale | **79.1 %** | 77.7 % |
| Spillover | **92.3 %** | 84.1 % |
| Taper al bordo | 10.6 dB | 6.3 dB |
| T antenna | **41.7 K** | 46.9 K |
| G/T | **33.7 dB/K** | 33.5 dB/K |
| S11 max | −21.9 dB | −19.1 dB |

Sulla 243 il nuovo feed vince su tutto: 5 K in meno di T antenna, +1.4 punti di efficienza, +0.25 dB di G/T. Il
corrugato f/D 0.6 sovra-illumina la 243 (bordo a −6 dB, 16 % di spillover).

## Quote (mm; FeedLab le mostra tutte nel progetto)

| | passo | slot w | parete tra slot | axi | delta | Di | Ds | d1 | d2…d8 | Ø esterno | lunghezza (con guida) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 24.048 GHz | 4.04 | 2.74 | 1.30 | 3.28 | 0.97 | 9.60 | 12.33 | 2.86 | 3.09 | 80.3 | 42.6 |
| 47.088 GHz | 2.06 | 1.40 | **0.66** | 1.68 | 0.49 | 4.90 | 6.30 | 1.46 | 1.58 | 41.0 | 22.8 |

In λ: passo 0.3240, w 0.6792 × passo, axi 0.2631, delta 0.0777, Di 0.7704, Ds 0.9892, d1 0.2297, d2…d8 0.2475.

- Centro di fase: 33.2 mm (24 GHz) / 16.9 mm (47 GHz) dietro il bordo anteriore del feed.
- Piastrina λ/4 già impostata: WR-42 a 24 GHz, WR-22 a 47 GHz (polarizzazione V).
- A 47 GHz le pareti tra gli slot sono 0.66 mm, slot 1.40 mm profondi 1.58 mm: si fa al tornio, ma con utensile
  stretto e passate leggere.

## Mesh cilindrica alle bande alte

La stessa geometria in λ sulla mesh cilindrica (`bor_cyl_sim.py`) simulata direttamente alla banda perde efficienza
salendo di frequenza (λ/24: 81.5 % a 10.368, 81.7 % a 24.048, 79.2 % a 35, 74.6 % a 47.088 GHz; a λ/80 a 47 GHz
76.1 %, S11 −17.8 dB). Il 3D cartesiano λ/20 dà invece 81.9 % a 24 e 81.7 % a 47 GHz, e la geometria dei 47 GHz
scalata a 24 GHz dà 82.1 %: con metallo PEC il problema è identico in λ, quindi l'errore è dello script cilindrico
alle frequenze alte (causa non ancora trovata, non è la parete fissa da 1 mm della guida di prolunga). Rimedio:
`EvalConfig(cyl_sim_ghz=10.368)` simula la geometria scalata a 10.368 GHz (dove il cilindrico è validato col 3D) e
riporta i risultati alla banda. I grafici η/f/D a λ/80 erano già simulati a 10.368 GHz: non cambiano. Il corrugato
f/D 0.4 a 24 GHz λ/80 (`corrugated_fine.py`) era simulato a 24 GHz, dove l'errore è ≈ 0.2 punti.

## File

- Ottimo: `results/axial_corrugated_fD0.75_243cyl_best.json`, storico `…_243cyl.jsonl`, conferma `…_243cyl_fine.json`.
- Campi lontani λ/80: `results/openems_fD0.75/axial_corrugated_{24.048,47.088}GHz_80cpl/`, confronto
  `results/openems_fD0.60/axial_corrugated_24.048GHz_80cpl/`.
- Viste 3D con la piastrina WR (solo visualizzazione): `results/preview_andrew243/`, `python fdtd/render_243.py`.
- Progetti FeedLab: `feeds/axial_corrugated_andrew243_fD0.75/` (anche in `results/feedlab/`, con il confronto
  `ref_corrugated_fD0.60_andrew243_24.048GHz_2.4m.feedlab.json`).

Rifare:

    python fdtd/optimize.py --family axial_corrugated --fD 0.75 --f0 24.048 --cyl --cpl 24 --budget 130 --tag 243cyl --x0 "[0.3804, 0.6960, 0.2106, 0.0607, 0.7764, 0.9318, 0.2080, 0.2482]"
    python fdtd/corrugated_243.py          # λ/80, 24.048 e 47.088 GHz
    python fdtd/corrugated_243.py ref      # confronto f/D 0.6
    python fdtd/export_feedlab.py --family axial_corrugated --fD 0.75 --tag 243cyl --bands 24.048,47.088 --dishes 2400 --offset --dish-fd 0.6905 --dish-f 1440 --openems-sub axial_corrugated_24.048GHz_80cpl,axial_corrugated_47.088GHz_80cpl --name axial_corrugated_andrew243_fD0.75

Limiti: offset trattata come parabola equivalente (nessuna asimmetria dell'offset sul feed); focale 1440 mm stimata
dal manuale; la ricerca è a λ/24 a 24 GHz direttamente (errore cilindrico ≈ 0.2 punti lì).
