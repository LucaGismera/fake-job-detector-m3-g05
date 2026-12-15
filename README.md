# Fake Job Posting Detector · Group G05

**Deep Learning and Software Engineering · Milestone 3**
Team: Celia Banegas Banegas · Luca Gismera Malumbres · Henny Sánchez Angulo

A web application that runs our fine-tuned **RoBERTa-base** model (Milestones 1 and 2) to decide whether a job posting is fraudulent. It is the moderation module described in Milestone 1: every new posting gets a fraud probability, and postings above the decision threshold go to a human moderator instead of being published.

Everything (Python, CPU-only PyTorch, the model and the web app) is packaged in **one Docker image**. The image runs on any laptop with Docker, without Python, a GPU or an internet connection.

---

## Quick start (for anyone who only wants to run it)

Requirements: **Docker Desktop** installed and running, and **Git with Git LFS** (included in Git for Windows) to get the large files.

```bash
git clone <URL of this repository>      # green "Code" button on GitHub
cd fake-job-detector-m3-g05
```

- **Windows:** double-click `scripts\run_demo.bat`.
- **macOS / Linux:** run `sh scripts/run_demo.sh`.

The script loads the ready-made image from `docker-image/g05-fake-job-detector.tar.gz`, starts the container, waits until the model is loaded and opens **http://localhost:8000**. No internet connection is needed after cloning. The same steps by hand:

```bash
docker load -i docker-image/g05-fake-job-detector.tar.gz
docker run -d --name g05-fake-job-detector -p 8000:8000 g05-fake-job-detector:latest
```

Step-by-step instructions for the other groups are in [`DEMO_GUIDE.md`](DEMO_GUIDE.md).

---

## Repository contents

```
fake-job-detector-m3-g05/
├── README.md                  this file
├── DEMO_GUIDE.md              step-by-step guide for the groups that run our system
├── VERIFICATION.md            checklist of the laptops where the container was tested
├── Dockerfile                 how the image is built (explained below)
├── docker-compose.yml         same as `docker run`, with `docker compose up -d`
├── .dockerignore              keeps data, training code, tests and the image file out of the build
├── .gitattributes             line endings + Git LFS for the large files
├── requirements.txt           pinned runtime dependencies of the app
│
├── app/                       the application that runs inside the container
│   ├── main.py                FastAPI server: REST API + serves the web page
│   ├── model_service.py       loads the model once; predict, batch predict, explain
│   ├── preprocessing.py       builds the model input from a posting (same as Milestone 2; also used by training)
│   └── static/
│       ├── index.html         the user interface (HTML + CSS + JavaScript, no external files)
│       ├── examples.json      6 example ads taken from the test split
│       └── favicon.svg
│
├── model/                     the fine-tuned model (copied into the image at build time)
│   ├── model.safetensors      fine-tuned RoBERTa weights (~500 MB, Git LFS)
│   ├── config.json, tokenizer.json, tokenizer_config.json
│   ├── inference_config.json  decision threshold, hyperparameters and test metrics (read by the app)
│   └── metrics.json           validation and test results of this model
│
├── docker-image/
│   └── g05-fake-job-detector.tar.gz   the ready-made Docker image (~855 MB, Git LFS)
│
├── data/
│   └── fake_job_postings.csv  training dataset: EMSCAD, Kaggle "Real / Fake Job Posting Prediction"
│                              (17,880 ads, 866 fraudulent)
│
├── training/
│   ├── train.py               fine-tunes RoBERTa and exports model/ (weights, tokenizer, threshold, metrics)
│   ├── hyperparameters.json   winning treatment of the Milestone 2 Design of Experiments
│   ├── requirements-train.txt
│   └── train_final_model_kaggle.ipynb   self-contained Kaggle notebook that ran train.py on a T4 GPU
│
├── scripts/                   helpers: .bat for Windows, .sh for macOS / Linux
│   ├── build_image.*          docker build
│   ├── export_image.*         docker save -> docker-image/g05-fake-job-detector.tar.gz
│   ├── run_demo.*             loads the image if needed, starts it, waits until the model is ready
│   └── stop_demo.*            stops and removes the container
│
├── docs/screenshots/          screenshots of the UI
│
└── tests/
    ├── smoke_test.py          checks a running container through the API (standard library only)
    └── sample_test_postings.csv   40 test-split ads to try the "Batch (CSV)" tab
```

`model.safetensors` and the image file are larger than GitHub's 100 MB file limit, so they are stored with **Git LFS**. `git clone` downloads them automatically when Git LFS is installed. Without it, they appear as small text "pointer" files: run `git lfs install` and then `git lfs pull` in the repository.

---

## The user interface

| Area | What it does |
|---|---|
| **New job posting** | Form with the dataset fields: title, company profile, description, requirements, benefits, employment type, industry, function, and the logo / screening questions / remote flags. Six example ads (3 fake, 3 real, all from the **test split**) load with one click. |
| **Model decision** | Fraud probability; a bar with the position against the decision threshold; the action (**Publish** or **Send to moderator**); number of tokens; a warning if the ad was cut at 512 tokens; inference time. |
| **Why?** | Explanation by occlusion. Each sentence is removed in turn, the ad is scored again, and the sentences that move the probability most are listed (red: towards fraudulent, green: towards legitimate). |
| **Moderation queue** | Every ad analysed in the session, with its decision and its label in the dataset when it is an example. |
| **Batch (CSV)** | Upload a CSV with the dataset columns (up to 300 rows). It downloads back with `fraud_probability`, `prediction` and `action` added. Try it with `tests/sample_test_postings.csv`. |
| **About the model** | Base model, version, hyperparameters, decision threshold and test metrics, read from `model/inference_config.json`. |

The page calls a REST API, which can also be used directly. Interactive documentation is at `http://localhost:8000/docs`.

| Endpoint | Purpose |
|---|---|
| `GET /api/health` | `ok` when the model is loaded (also used by the Docker health check) |
| `GET /api/info` | model version, threshold, hyperparameters, test metrics |
| `GET /api/examples` | the example ads |
| `POST /api/predict` | one posting (JSON) → probability, label, action, tokens |
| `POST /api/explain` | one posting → the most influential sentences |
| `POST /api/predict-csv` | CSV file → the same CSV with predictions |

Screenshots: see `docs/screenshots/`.

---

## The model

The model is the result of Milestones 1 and 2:

- **Base model:** `roberta-base` (125M parameters), chosen in Milestone 1 against BERT-base and ModernBERT-base.
- **Task:** binary classification, legitimate (0) or fraudulent (1).
- **Input text** (`app/preprocessing.py`): identical to the Milestone 2 notebook. It was checked to give the same text for all 17,880 ads.
  - Short fields come first: title, location, department, salary, employment type, experience, education, industry, function.
  - Then the remote / logo / screening-questions flags.
  - Then the long fields: company profile, description, requirements, benefits.
  - Empty fields are left out, HTML is removed, the anonymised `#URL_…#`, `#EMAIL_…#` and `#PHONE_…#` become `[URL]`, `[EMAIL]` and `[PHONE]`, and the text is cut at 512 tokens.
- **Data:** exact duplicates are removed (17,551 ads left, 856 fraudulent). Then a stratified 70 / 15 / 15 split with seed 42 gives train 12,285, validation 2,633 and test 2,633. This is the same split as Milestone 2.
- **Hyperparameters** (`training/hyperparameters.json`): the winning treatment of the Milestone 2 2³ factorial DoE (40 runs, ANOVA).

| Hyperparameter | Value | Origin |
|---|---|---|
| Learning rate | 2e-5 | DoE factor A (best level) |
| Batch size | 32 (2 × 16 with gradient accumulation) | DoE factor B (best level) |
| Class-weighted loss | no | DoE factor C (best level) |
| Epochs / max length / warm-up / weight decay / grad clipping | 3 / 512 / 10 % / 0.01 / 1.0 | context variables, constant in the DoE |
| Seed | 3 | the replicate of this treatment with the best validation F1 (0.903) |
| Decision threshold | 0.5 | the threshold used for the DoE response variable |

- **Training** (`training/train.py`): the same loop as the `run` function of Milestone 2. It uses AdamW, a linear schedule with warm-up, fp16 mixed precision on a T4 GPU, and takes about 17 minutes.

**Milestone 2 result for this configuration** (test set, mean ± std over 5 replicates):

| F1 (fraud) | Precision (fraud) | Recall (fraud) | PR-AUC |
|---|---|---|---|
| 0.842 ± 0.009 | 0.924 ± 0.019 | 0.773 ± 0.027 | 0.912 ± 0.005 |

**The model inside the Docker image** (`g05-roberta-20261214`, trained on 14/12/2026 on a Kaggle Tesla T4 in 16.3 minutes):

| Split | F1 (fraud) | Precision (fraud) | Recall (fraud) | PR-AUC | Accuracy |
|---|---|---|---|---|---|
| Validation (2,633 ads) | 0.906 | 0.957 | 0.860 | 0.948 | 0.991 |
| **Test (2,633 ads)** | **0.840** | **0.909** | **0.781** | **0.909** | 0.986 |

The test F1 is within one standard deviation of the Milestone 2 result, so the final run reproduces the DoE outcome. These numbers are stored in `model/metrics.json` and shown in the *About the model* tab of the UI.

### Re-training the model

The model in `model/` was produced with `training/train_final_model_kaggle.ipynb`. That notebook is self-contained: it carries a copy of `app/` and `training/` and downloads the dataset. To retrain, import it on Kaggle, turn on the T4 GPU and Internet, and press *Run All* (about 20 minutes). Then unzip the resulting `model.zip` into `model/`. On any machine with a GPU you can also run:

```bash
pip install -r training/requirements-train.txt
python training/train.py --data data/fake_job_postings.csv --out model
```

---

## How the Docker image is built

```dockerfile
FROM python:3.12-slim                                     # small official Python image
RUN pip install torch==2.15.0 --index-url https://download.pytorch.org/whl/cpu   # CPU-only PyTorch (~4x smaller than the CUDA build)
COPY requirements.txt . && RUN pip install -r requirements.txt                   # pinned versions = same as training
COPY model/ ./model/                                      # the model is baked into the image -> works offline
RUN test -f model/config.json                             # the build fails early if the model is missing
COPY app/ ./app/
USER appuser                                              # does not run as root
HEALTHCHECK ... /api/health                               # Docker knows when the model is ready
CMD uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Design decisions:

- **Same versions as training:** `transformers` is pinned to the version used in the training notebook, so the saved model always loads.
- **Model inside the image:** at the demo the other group only needs the image. There is no download from Hugging Face at start-up (`HF_HUB_OFFLINE=1`).
- **CPU only:** laptops have no NVIDIA GPU. One prediction takes about 0.5-1 s on a laptop CPU, and "Why?" about 10-15 s.
- **Layer order:** dependencies first, then model, then code. Changing the UI rebuilds only the last layer in seconds.
- **`.dockerignore`:** the dataset, training code and tests are not copied, so the image stays small.

### Build, run and share (team)

```bash
docker build -t g05-fake-job-detector:latest .          # scripts\build_image.bat
docker run -d --name g05-fake-job-detector -p 8000:8000 g05-fake-job-detector:latest
python tests/smoke_test.py                               # checks the running container
docker save g05-fake-job-detector:latest | gzip > docker-image/g05-fake-job-detector.tar.gz   # scripts\export_image.bat
```

The image is built for `linux/amd64`. On an Apple Silicon Mac it runs through emulation, which is slower but works.

---

## Verification

The assignment requires the container to work on the laptops of the 3 members of the group and the 3 members of the assigned group. The results are recorded in [`VERIFICATION.md`](VERIFICATION.md).

## Dataset and licences

- **Dataset:** EMSCAD, Vidros, S., Kolias, C., Kambourakis, G. & Akoglu, L. (2017). *Automatic Detection of Online Recruitment Frauds.* Future Internet 9(1), 6. Kaggle mirror: https://www.kaggle.com/datasets/shivamb/real-or-fake-fake-jobposting-prediction
- **Base model:** RoBERTa-base (MIT licence), Liu et al. (2019).
