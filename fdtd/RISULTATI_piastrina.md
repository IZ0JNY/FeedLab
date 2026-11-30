# Assieme WR-90 + piastrina λ/4 + Skobelev, verifica openEMS a 100 celle/λ

Opzione «Includi piastrina λ/4 + guida WR» di FeedLab 0.4.34 (richiesta di HB9DRI). Script:
`fdtd/verify_plate_100.py`, risultati in `fdtd/results/plate_verify_100cpl.json` (run GitHub 46433103281).

Skobelev a 10.368 GHz, f/D 0.6, piastrina WR-90 progettata da FeedLab (apertura 24.05 × 16.76 mm, raggio 2 mm,
spessore 7.52 mm), quarto di modello, 100 celle/λ, banda ±5 %.

| Modello | S11 a f0 | S11 peggiore in banda | η sulla parabola | Spillover | Illuminazione | Dmax |
|---|---|---|---|---|---|---|
| WR-90 + piastrina + tromba (porta TE10) | −22.6 dB | −16.4 dB | 76.5 % | 90.3 % | 84.9 % | 12.24 dBi |
| Sola tromba (porta TE11 circolare) | −25.0 dB | −18.1 dB | 76.6 % | 90.5 % | 84.8 % | 12.25 dBi |

La piastrina non cambia il lobo (η entro 0.1 punti): cambia solo l'adattamento visto dalla guida WR, che a f0
resta sotto −22 dB. Ai bordi della banda ±5 % sale a circa −16.5 dB (la sola tromba arriva a −18 dB).

Nota sul modello: dietro la piastrina c'è la flangia della WR (5 mm, stesso contorno della piastrina). Senza,
l'apertura λ/4, più larga della guida nuda, lasciava uscire campo all'indietro (spillover −5 punti a 30 celle/λ).
