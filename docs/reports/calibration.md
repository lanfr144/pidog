# Calibration - 2026-12-27

Photos used: 1502 (both photos). Temperature T = **0.78** (sharpens an under-confident model).

| | before (T=1) | after |
|---|---|---|
| negative log-likelihood | 0.264 | 0.248 |
| expected calibration error (ECE) | 0.040 | 0.008 |

Limit per class (smallest limit with at least 90% of the answers of the class in the right bin; paper and cardboard share a bin):

| class | limit | answers at that limit | share right |
|---|---|---|---|
| paper | 0.40 | 245 | 0.93 |
| cardboard | 0.40 | 186 | 0.94 |
| glass | 0.55 | 184 | 0.91 |
| plastic | 0.40 | 285 | 0.93 |
| metal | 0.40 | 236 | 0.97 |

A limit of 0.95 with no answers means: not enough photos to trust a lower one. These numbers are suggestions for `CONF_THRESHOLDS` (spec 5.10), tuned on the same photos as the temperature: check them on photos that were in neither.

Suggestion for `.env`: `CONF_THRESHOLDS=paper=0.40,cardboard=0.40,glass=0.55,plastic=0.40,metal=0.40`
