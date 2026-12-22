# Performance measurements

## Latency: GET /api/status round-trip time

Measured on the phone with the dashboard's built-in timer (`performance.now()` before
and after `fetch("/api/status")`, shown as "round trip X ms"). The board was powered
over USB; only the phone was connected to CN-Team15. The first 10 consecutive
measurements at each position are reported.

| Run | Phone at 1 m (ms) | Phone at far end of room (ms) |
|-----|-------------------|-------------------------------|
| 1 | 51 | 52 |
| 2 | 48 | 44 |
| 3 | 46 | 57 |
| 4 | 38 | 48 |
| 5 | 53 | 43 |
| 6 | 47 | 47 |
| 7 | 52 | 51 |
| 8 | 46 | 50 |
| 9 | 49 | 48 |
| 10 | 54 | 56 |
| **Average** | **48.4** | **49.6** |
| **Median** | 48.5 | 49.0 |
| **Min / max** | 38 / 54 | 43 / 57 |

## Touch delay: touch to counter update on phone

Video: board and phone filmed together at 30 fps (1 frame = 33 ms), 10 touches.
Polling interval used by the dashboard: 400 ms.

Measured from the frame where the fingertip leaves the GPIO 4 pin to the first frame
where the new count is shown on the phone (see README for why the release is used).
Reading accuracy: about ±1–2 frames (±33–67 ms).

| Touch | Frames | Delay (ms) |
|-------|--------|------------|
| 1 | 7 | 233 |
| 2 | 4 | 133 |
| 3 | 6 | 200 |
| 4 | 1 | 33 |
| 5 | 1 | 33 |
| 6 | 10 | 333 |
| 7 | 7 | 233 |
| 8 | 12 | 400 |
| 9 | 12 | 400 |
| 10 | 4 | 133 |
| **Average** | | **213** |
| **Min / max** | | 33 / 400 |
