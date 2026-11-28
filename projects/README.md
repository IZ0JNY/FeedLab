# Progetti FeedLab pronti / Ready-made FeedLab projects

Ogni progetto ha tre file con lo stesso nome / every project has three files with the same name:

| File | Cosa contiene / Contents |
|---|---|
| `*.feedlab.json` | file di progetto: in FeedLab **📦 Output di progetto → 🌐 Progetti dal repository pubblico**, oppure **📂 Apri progetto** / project file: open it in FeedLab |
| `*.pdf` | disegno meccanico quotato (sezione, quote, tolleranze) / dimensioned mechanical drawing |
| `*.step` | modello 3D per CAD e CNC / 3D model for CAD and CNC |

## `fD0.40/`: feed per f/D 0.4 / feeds for f/D 0.4

Ottimizzati con openEMS (`fdtd/`, `fdtd/RISULTATI_fD040.md`) a 10.368 e 24.048 GHz, per parabole primo fuoco da
3 m e 3.7 m (il feed è lo stesso, cambia solo la parabola nel progetto). Optimised with openEMS at 10.368 and 24.048 GHz
for 3 m and 3.7 m prime-focus dishes (same feed, only the dish in the project differs).

| Feed | Efficienza / efficiency |
|---|---|
| Axial corrugated (8 scanalature / slots), `feed04_corrugated_*` | 83.5 % |
| VE4MA (choke), `ve4ma_*` | 80.3 % |
| Chaparral, `chaparral_*` | 80.1 % |
| Large W2IMU 30°, `large_w2imu_30_*` | 73.5 % |

I disegni e i modelli si rigenerano con / drawings and models are rebuilt with `python projects/build_drawings.py`.
