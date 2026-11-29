# Progetti FeedLab dei feed ottimizzati con openEMS

File `.feedlab.json` da aprire in FeedLab con «📂 Apri progetto» (nessuna ricompilazione: sono progetti). Una cartella per feed;
nel nome banda e parabola (il feed è lo stesso per ogni Ø della stessa banda, cambiano solo i risultati della parabola).

| Cartella | Feed | Parabola | Simulazione dei risultati |
|---|---|---|---|
| `axial_corrugated_fD0.40/` | Axial Corrugated ottimizzato | primo fuoco f/D 0.4, 3 e 3.7 m | **10 GHz λ/150, 24 GHz λ/80** (mesh cilindrica) |
| `chaparral_fD0.40/`, `ve4ma_fD0.40/` | choke ottimizzati | primo fuoco f/D 0.4, 3 e 3.7 m | λ/24 |
| `large_w2imu_fD0.40/`, `large_w2imu_30_fD0.40/` | W2IMU large flare | primo fuoco f/D 0.4, 3 e 3.7 m | λ/24 |
| `axial_corrugated_andrew243_fD0.75/` | Axial Corrugated a basso rumore (f/D eq. 0.75) | Andrew / Channel Master 243, offset 2.4 m (f/D eq. 0.69), 24 e 47 GHz | λ/80 (mesh cilindrica) |
| `axial_corrugated_passo4_andrew243_fD0.78/` | Axial Corrugated passo λ/4 (f/D offset 0.7 = eq. 0.78) | Andrew 243, 24 e 47 GHz | λ/80 (mesh cilindrica) |
| `axial_corrugated_cnc_andrew243_fD0.78/` | Axial Corrugated 47 GHz da tornio (slot ≥ 1 mm, dente ≥ 0.8 mm) | Andrew 243, f/D offset 0.7 | λ/80 (mesh cilindrica) |
| `tromba_piramidale_offset_fD0.65/` | tromba piramidale da WR | offset f/D eq. 0.65, 100-240 cm | 3D λ/24 |

Piastrina λ/4 WR già impostata (scheda «Piastrina WR») per i feed circolari; la tromba piramidale si monta direttamente sulla
flangia WR. Dettagli: `fdtd/RISULTATI_fD040.md`, `fdtd/RISULTATI_offset_fD065.md`, `fdtd/RISULTATI_andrew243.md`. Sorgenti: `fdtd/results/feedlab/`.
