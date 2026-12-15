# Verification of the Docker container

The assignment requires the container to work on the laptops of the **3 members of G05** and the **3 members of the assigned group**. The demo is on 21 December at 15:00, in Cluster 1 with G05, G13 and G08.

On each laptop:

1. Install Docker Desktop.
2. Run `scripts/run_demo.bat` (Windows) or `sh scripts/run_demo.sh` (macOS/Linux).
3. Analyse one fake and one real example.
4. Press "Why?".
5. Run `python tests/smoke_test.py` if Python is available.

| # | Group | Person | OS / chip | Docker version | Image source (Hub / .tar) | UI loads | Prediction OK | "Why?" OK | Date |
|---|---|---|---|---|---|---|---|---|---|
| 1 | G05 | Celia Banegas Banegas | | | | | | | |
| 2 | G05 | Luca Gismera Malumbres | Windows 11 / x64 (8 CPUs, no GPU) | Docker Desktop 4.94.0 (Engine 29.8.2) | .tar.gz (built here, then removed and loaded again with run_demo.bat) | Yes | Yes (5/6 examples) | Yes (~11 s) | 15/12/2026 |
| 3 | G05 | Henny Sánchez Angulo | | | | | | | |
| 4 | G__ | | | | | | | | |
| 5 | G__ | | | | | | | | |
| 6 | G__ | | | | | | | | |

Problems found and how they were solved:

- `run_demo.bat` did not load the `.tar.gz` (a variable set inside an `if ( ... )` block is empty in that same block in cmd) and its "model ready" check never matched. Rewritten with labels and `findstr`, then verified by removing the image and loading it again from the file.
- The image stored the model twice (`chown -R` layer). Fixed with `COPY --chown`: 3.5 GB to 2.8 GB on disk.
- "Why?" took about 19 s. It now only tries the sentences that fit in the 512 tokens the model reads: about 11 s.

