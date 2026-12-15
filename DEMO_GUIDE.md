# Demo guide: from GitHub to the running app

This guide takes you from zero to Group G05's fake job posting detector running on your laptop, in about 15 minutes. Most of that time is spent on downloads. You do not need Python, a GPU or any knowledge of the project.

**What you will end up with:** the web app open at **http://localhost:8000**, running inside Docker with our fine-tuned RoBERTa model.

---

## Step 1. Install the two programs you need (skip what you already have)

| Program | Why | Where |
|---|---|---|
| **Git** (includes **Git LFS**) | To download the repository and its large files | https://git-scm.com/downloads (Windows: keep the default options) |
| **Docker Desktop** | To run the app | https://www.docker.com/products/docker-desktop/ |

Notes for Docker Desktop on **Windows**:
- The installer may ask to enable **WSL 2**. Accept and **restart the computer** if it asks.
- After installing, open Docker Desktop once, accept the terms and wait until the bottom-left corner says **"Engine running"**.

Check that both work. Open **PowerShell** (Windows) or **Terminal** (macOS / Linux) and run:

```bash
git --version
git lfs version
docker --version
```

All three must print a version number. If `git lfs version` fails on macOS / Linux, install Git LFS from https://git-lfs.com.

## Step 2. Download the repository

In the same terminal, go to the folder where you want the project (for example your Desktop) and clone it:

```bash
cd Desktop
git lfs install
git clone https://github.com/LucaGismera/fake-job-detector-m3-g05.git
cd fake-job-detector-m3-g05
```

The clone downloads about **1.4 GB**: the model (~500 MB) and the Docker image (~855 MB). It can take a few minutes.

**Check that the large files arrived:**

```bash
git lfs ls-files
```

You should see `docker-image/g05-fake-job-detector.tar.gz` and `model/model.safetensors`. In the file explorer, `docker-image/g05-fake-job-detector.tar.gz` must be about **855 MB**. If it is only a few hundred bytes, run `git lfs pull` and wait.

## Step 3. Start the app

Make sure Docker Desktop is open and says **"Engine running"**. Then:

- **Windows:** in the project folder, open `scripts` and double-click **`run_demo.bat`**. Or, from the terminal:

  ```bash
  scripts\run_demo.bat
  ```

- **macOS / Linux:**

  ```bash
  sh scripts/run_demo.sh
  ```

What happens:
1. **The first time only:** it loads the image from `docker-image/g05-fake-job-detector.tar.gz` (1-2 minutes, "Loading the image…").
2. It starts the container and waits until the model is loaded ("Waiting for the model to load…").
3. It prints **"Running on http://localhost:8000"** and opens the browser.

When the label in the top-right corner of the page says **"Model ready · threshold 0.5"**, the app is working.

If you prefer to type the Docker commands yourself, run this from the project folder:

```bash
docker load -i docker-image/g05-fake-job-detector.tar.gz
docker run -d --name g05-fake-job-detector -p 8000:8000 g05-fake-job-detector:latest
```

Then open http://localhost:8000 and wait about 20 seconds for the model to load.

## Step 4. Check that it works (3 minutes)

1. Click the example **"Fake: Data Entry"** and press **Analyse posting**. The result should be about **98 %, Send to moderator**.
2. Click a green example (a real ad) and analyse it. The result should be about **0 %, Publish**.
3. Press **"Why?"**. After about 10-15 seconds you see the sentences that pushed the decision.
4. Try **"Fake: Assistant position…"**. This is a scam the model **misses**. Our recall is 0.78, so about 1 in 5 fake ads gets through.
5. Open the tabs **Moderation queue** and **About the model**.

Optional, if you have Python installed: `python tests/smoke_test.py` checks the API and should end with "Smoke test passed".

Please write your result in the table of `VERIFICATION.md` (name, operating system, Docker version, date).

## Step 5. Stop it when you finish

- **Windows:** double-click `scripts\stop_demo.bat`.
- **macOS / Linux:** `sh scripts/stop_demo.sh`.
- Or run `docker rm -f g05-fake-job-detector`.

To free the disk space (about 2.8 GB): `docker rmi g05-fake-job-detector:latest`. Starting it again later takes only a few seconds while the image is still loaded.

---

## If something goes wrong

| Problem | Fix |
|---|---|
| "Docker is not running" / "cannot connect to the Docker daemon" | Open Docker Desktop and wait until it says "Engine running". Then run `run_demo.bat` again. |
| Docker Desktop asks for WSL or does not start (Windows) | Accept the WSL 2 installation and restart the computer. |
| `git lfs` is not recognized | Install Git LFS (https://git-lfs.com), run `git lfs install` and then `git lfs pull` in the project folder. |
| "docker load failed", or the `.tar.gz` is only a few hundred bytes | The large file did not download. Run `git lfs pull` in the project folder. |
| "port is already allocated" / "the container could not start" | Another program uses port 8000. Run `scripts\run_demo.bat 8080` (or `sh scripts/run_demo.sh 8080`) and open http://localhost:8080. |
| The page says "Model not loaded", or "the model did not load in 2 minutes" | Wait 20 seconds and reload. If it persists, run `docker logs g05-fake-job-detector` and send us the output. |
| Not enough disk space | You need about 5 GB free: 1.4 GB for the repository plus 2.8 GB for the loaded image. |
| Very slow on a Mac with an M chip | This is normal: the image runs through emulation. It still works. |
