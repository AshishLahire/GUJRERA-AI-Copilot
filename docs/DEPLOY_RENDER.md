# Deploying GujRERA Saathi on Render (real data)

The deployed app runs on the 16,257 registered projects from the public GUJRERA portal
(`data/gujrera/public_projects.json.gz`). It has no demo data and no demo window.

## Set up

1. Push this repository to GitHub (already done for `main`).
2. In Render: **New → Blueprint**, choose the repository. `render.yaml` sets everything below.
   (For an existing web service, set the same values by hand.)

| Setting | Value |
|---|---|
| Runtime | Python (`.python-version` is 3.11.9) |
| Build command | `pip install -r requirements-render.txt && python scripts/build_real_db.py` |
| Start command | `python -m uvicorn gujrera.api.server:app --host 0.0.0.0 --port $PORT` |
| Health check path | `/api/gujrera/health` |

Environment variables (Blueprint generates the first three):

| Variable | Purpose |
|---|---|
| `GUJRERA_DEMO_PASSWORD` | Password for the standard accounts: `officer_state` (statewide), `officer_<district>`, `citizen_01`. Read it under Environment. If it is missing, a random one is created and written to the log once. |
| `GUJRERA_AUTH_SECRET`, `GUJRERA_HASH_SECRET` | Sign logins and hash tracking codes. Never run a public site on the defaults, which are in the repository. |
| `GUJRERA_SEMANTIC_SEARCH=false`, `GUJRERA_RAG_LLM=false`, `GUJRERA_ANALYTICS_LLM=false`, `GUJRERA_LLM_ROUTER=false` | A small instance has no language model or embedding model. |

## What a small Render instance does and does not do

* Works: the citizen assistant on real records (projects, delays, districts, the ad check, the before-you-buy report,
  the interest calculator, the agreement checker), law questions by section number and keywords, the officer's
  standard reports, exports, accounts, audit log, data onboarding, accuracy console.
* Law search without the embedding model: the right provision is in the top 3 for 46 of 46 standard questions
  (first for 39), and for 14 of 23 questions written in a buyer's own words (with the model: 22 of 23).
* Not available: questions that need the language model (unusual wording, officer questions with no standard report),
  speech input, and OCR of scanned circulars (needs the Tesseract program).
* Internal records (scrutiny, notices, defaults, penalties, promoter dues) are empty: the public portal does not publish
  them. They load from the department's export through **Data onboarding**.
* The free plan sleeps when idle (the first request takes about a minute) and its disk is erased on each deploy or
  restart: anything entered on the site (accounts added, complaints, uploads) is lost then. The records themselves
  are rebuilt from the repository.
* For law search by meaning, use a plan with 2 GB or more, install `requirements-render-semantic.txt` as well, and set
  `GUJRERA_SEMANTIC_SEARCH=true`.

## Changing the frontend

The server serves the built UI from `gujrera/web`. After changing anything in `frontend/`:

```
cd frontend
npm run build:deploy
```

then commit `gujrera/web`.

## Run the same thing locally

```
python scripts/build_real_db.py
python -m uvicorn gujrera.api.server:app --port 8000
```

open http://localhost:8000.
