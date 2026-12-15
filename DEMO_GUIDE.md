# Demo guide: running Group G05's system on your computer

You need **Docker Desktop** installed and running (whale icon in the taskbar, "Engine running"). No Python or GPU is needed.

## Steps

1. Get the project, in one of these two ways:
   - **With Git:** `git clone <URL of the repository>`. Git LFS must be installed; it comes with Git for Windows. If `docker-image/g05-fake-job-detector.tar.gz` is only a few hundred bytes, run `git lfs install` and then `git lfs pull` inside the folder.
   - **Without Git:** copy the folder we give you (USB stick or Google Drive). It must contain `docker-image/g05-fake-job-detector.tar.gz` and the `scripts/` folder.
2. Start the system:
   - **Windows:** double-click `scripts\run_demo.bat`.
   - **macOS / Linux:** open a terminal in the project folder and run `sh scripts/run_demo.sh`.

   The first time, it loads the image (1-2 minutes). Then it starts the container, waits until the model is loaded and opens **http://localhost:8000**.
3. Check that the label in the top-right corner says **"Model ready"**.

If you prefer to type the commands yourself, run them in the project folder:

```bash
docker load -i docker-image/g05-fake-job-detector.tar.gz
docker run -d --name g05-fake-job-detector -p 8000:8000 g05-fake-job-detector:latest
```

Then open http://localhost:8000 in a browser.

## What to try (3 minutes)

1. Click the example **"Fake: Data Entry"** and press **Analyse posting**. The model gives it about 98 % and sends it to the moderator.
2. Click a green example (a real ad) and analyse it. It gets about 0 % and is published.
3. Press **"Why?"** to see which sentences pushed the decision. It takes about 10-15 seconds on a laptop.
4. Try **"Fake: Assistant position…"**. This is a scam that the model **misses**. Our recall on the test set is 0.78, so about 1 in 5 fake ads gets through, and this example shows that.
5. Write your own ad. For example, a vague "work from home, earn $5,000 a week, no experience needed" offer with no company profile.
6. Open the **Moderation queue** and **About the model** tabs.

## When you finish

Run `scripts\stop_demo.bat` (or `sh scripts/stop_demo.sh`), or `docker rm -f g05-fake-job-detector`.

To also delete the image: `docker rmi g05-fake-job-detector:latest`.

## If something goes wrong

| Problem | Fix |
|---|---|
| "Docker is not running" / "cannot connect to the Docker daemon" | Open Docker Desktop and wait until it says "Engine running". |
| "docker load failed" or the `.tar.gz` file is tiny | The large file was not downloaded: run `git lfs install` and then `git lfs pull`, or copy the file from our USB stick. |
| "port is already allocated" / "could not start" | Another program is using port 8000. Run `scripts\run_demo.bat 8080` (or `sh scripts/run_demo.sh 8080`) and open http://localhost:8080. |
| The page says "Model not loaded" | Wait 20 seconds and reload. If it persists, run `docker logs g05-fake-job-detector` and show it to us. |
| Slow on a Mac with an M chip | This is normal: the image runs through emulation. It still works. |
