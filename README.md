# Blog Agent

**An AI agent that researches, writes and publishes blog posts, with you approving each step.**

Give it a topic. It proposes a plan, waits for your approval, researches every section on the web in parallel, writes a cited draft, reviews its own work, lets you mark up and revise the draft, draws pictures if you want them, and then exports the blog or posts it as a draft to your own dev.to or WordPress account.

Every user brings their own AI key (Claude, Gemini, OpenAI or Cerebras), so the person running the site never pays for other people's model use.

**Live app:** [blog-generating-and-publishing-agent-1.onrender.com](https://blog-generating-and-publishing-agent-1.onrender.com)
**API:** [blog-generating-and-publishing-agent.onrender.com](https://blog-generating-and-publishing-agent.onrender.com/docs) (interactive docs at `/docs`)

> Both run on Render's free plan, which sleeps when idle. The first request after a quiet spell can take up to a minute.

![Python](https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![LangGraph](https://img.shields.io/badge/LangGraph-1C3C3C?logo=langchain&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-4169E1?logo=postgresql&logoColor=white)
![React](https://img.shields.io/badge/React-TypeScript-61DAFB?logo=react&logoColor=black)
![Tailwind CSS](https://img.shields.io/badge/Tailwind_CSS-v4-06B6D4?logo=tailwindcss&logoColor=white)

---

## Contents

- [Features](#features)
- [How it works](#how-it-works)
- [Tech stack](#tech-stack)
- [Project structure](#project-structure)
- [Run it locally](#run-it-locally)
- [Configuration](#configuration)
- [Bring your own AI key](#bring-your-own-ai-key)
- [Publishing](#publishing)
- [Deploying](#deploying)
- [API overview](#api-overview)
- [Testing](#testing)
- [Security](#security)
- [Adding sample blogs](#adding-sample-blogs)
- [Troubleshooting](#troubleshooting)

---

## Features

**You stay in control**
- **Plan approval.** The agent proposes the sections first. Rename, reorder (drag and drop), add or remove them before any research starts.
- **Live research view.** See which section is being researched, the search queries it is running and the sources it found.
- **Mark up the draft.** Select any passage and ask for a change, highlight or circle parts, or give one instruction for the whole blog. The agent revises only what you asked for.
- **You choose the ending.** Download Markdown or HTML, or post a draft to dev.to or WordPress.

**Quality**
- Parallel research per section, with an evaluator that checks the sources and searches again when they are thin.
- Numbered citations that link to the real sources.
- An automatic review pass before you see the draft.
- Optional reference links and PDFs for the agent to draw on.

**Your own keys, your own accounts**
- Writing model from **Claude, Google Gemini, OpenAI or Cerebras**, with the model list loaded live from your key.
- Optional **image model** (Gemini or OpenAI). Without one, blogs are simply text only.
- Publishing to **your own** dev.to and WordPress accounts.
- Every key is checked before saving, stored encrypted, never shown again, and deletable at any time.

**Transparency**
- **Token usage per blog**: totals, an estimated cost, a breakdown by stage (plan, research, writing, review) and the pictures drawn.
- A daily run limit per user.

**Everything else**
- Email and password or **Continue with Google** sign-in.
- Sample blogs on first sign-in, always reachable from the Samples menu.
- Delete any blog, with its files and pictures.

---

## How it works

The agent is a [LangGraph](https://www.langchain.com/langgraph) state graph. It pauses at three points and waits for you (shown in green). Every step is saved to Postgres, so a run survives a server restart and picks up where it stopped.

```mermaid
flowchart LR
    A[Topic, keywords,<br/>links and PDFs] --> B[Read references]
    B --> C[Plan sections]
    C --> D{{You approve<br/>the plan}}
    D --> E[Research each section<br/>in parallel]
    E --> F[Number the sources]
    F --> G[Write the draft]
    G --> H[Self-review<br/>and revise]
    H --> I{{You review<br/>and mark up}}
    I -->|change requests| H
    I --> J[Draw pictures<br/>optional]
    J --> K{{You choose<br/>the output}}
    K --> L[Download<br/>Markdown or HTML]
    K --> M[Post a draft to<br/>dev.to or WordPress]

    classDef you fill:#e8efec,stroke:#2f5d50,color:#1f3d35
    class D,I,K you
```

| Stage | Graph nodes | What happens |
|---|---|---|
| Plan | `process_references`, `plan_research`, `approve_sub_topics` | Reads your links and PDFs, proposes sections, waits for approval |
| Research | `research_worker` (one per section, in parallel), `number_sources` | Searches the web with Tavily, checks source quality, retries weak sections |
| Writing | `generate_blog` | Writes the full draft with numbered citations |
| Review | `evaluate_blog`, `auto_revise`, `human_review`, `apply_selection_edit`, `apply_prompt_edit` | Self-review, then your edits |
| Output | `generate_images`, `prepare_publish_meta`, `choose_output`, `export_files`, `publish_to_platforms` | Pictures, title and tags, export or publish |

Each run uses its owner's keys. The executor puts the user's AI settings in a context variable that LangGraph carries into every node, including the parallel research workers. A callback records every model call, and those records become the Usage panel.

---

## Tech stack

| Layer | Tools |
|---|---|
| Agent | LangGraph, LangChain (`langchain-anthropic`, `langchain-google-genai`, `langchain-openai`, `langchain-cerebras`) |
| Web search | Tavily |
| Backend | FastAPI, SQLAlchemy 2, Alembic, psycopg 3, Pydantic Settings |
| Database | PostgreSQL 16 (Neon in production), also the LangGraph checkpointer |
| Auth and secrets | JWT, Google Identity Services, Fernet encryption for stored keys |
| Frontend | React, TypeScript, Vite, Tailwind CSS v4, React Router, dnd-kit, marked and DOMPurify |
| Hosting | Render (Docker web service for the API, static site for the frontend) |

---

## Project structure

```
Blog_Generating_and_Publishing_Agent/
├── blog_agent/                  # Backend (FastAPI + LangGraph)
│   ├── app/
│   │   ├── api/                 # Routes: auth, runs, accounts (AI keys, publishing), images
│   │   ├── core/                # Settings, encryption, rate limits
│   │   ├── db/                  # SQLAlchemy models and session
│   │   ├── graph/               # LangGraph builder, state and nodes
│   │   ├── llm/                 # Providers, per-run AI context, model factory
│   │   ├── prompts/             # Planner, researcher, writer and reviewer prompts
│   │   ├── schemas/             # Request and response models
│   │   └── services/            # Runs, usage and pricing, images, publishers, progress
│   ├── migrations/              # Alembic migrations
│   ├── scripts/                 # predeploy_check, smoke_llm
│   ├── tests/                   # pytest suite
│   ├── Dockerfile
│   ├── docker-compose.yml       # Local Postgres (and optionally the API)
│   ├── requirements.txt         # Direct dependencies
│   └── requirements.lock        # Exact pinned versions (used by Docker)
└── frontend/                    # React app
    └── src/
        ├── components/          # UI kit, model picker, step screens, usage panel
        ├── lib/                 # API client, auth, providers, samples
        ├── pages/               # My blogs, New blog, Blog page, Accounts, Welcome, Sign in
        └── samples/             # Sample blogs shown to new users (Markdown)
```

---

## Run it locally

### What you need

- Python 3.13
- Node.js 22
- Docker Desktop (for the local Postgres)
- A [Tavily](https://tavily.com) API key for web search
- An AI key from Claude, Gemini, OpenAI or Cerebras. You add it in the app, not in `.env`.

### 1. Backend

```bash
git clone https://github.com/anjiltimsina/Blog_Generating_and_Publishing_Agent.git
cd Blog_Generating_and_Publishing_Agent/blog_agent

python -m venv .venv
# Windows (PowerShell):  .venv\Scripts\Activate.ps1
# macOS / Linux:         source .venv/bin/activate

pip install -r requirements.lock
```

Create your settings file and fill it in (see [Configuration](#configuration)):

```bash
cp .env.example .env          # Windows: copy .env.example .env
```

Generate the two secrets and paste them into `.env`:

```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"                                # JWT_SECRET
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"   # ENCRYPTION_KEY
```

Start Postgres, create the tables and run the API:

```bash
docker compose up -d db
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

Check everything is set up:

```bash
python -m scripts.predeploy_check
```

The API is now at <http://127.0.0.1:8000>, with interactive docs at <http://127.0.0.1:8000/docs>.

### 2. Frontend

In a second terminal:

```bash
cd frontend
npm install
echo VITE_API_URL=http://127.0.0.1:8000 > .env.local
npm run dev
```

Open <http://localhost:5173>. Make sure `CORS_ORIGINS` in the backend `.env` includes `http://localhost:5173`.

### 3. First blog

1. Register (or use Continue with Google).
2. Look through the sample blogs, then add your AI key on the next screen.
3. Click **New blog**, give it a topic and follow the steps.

---

## Configuration

All backend settings live in `blog_agent/.env`. **Never commit this file.**

| Variable | Required | Description |
|---|---|---|
| `DATABASE_URL` | Yes | Postgres connection string, e.g. `postgresql+psycopg://blog:blog@127.0.0.1:5433/blog_agent` |
| `JWT_SECRET` | Yes | Signs login tokens. At least 32 random characters. |
| `ENCRYPTION_KEY` | Yes | Fernet key that encrypts every stored user key. Keep it safe: losing it makes saved keys unreadable. |
| `TAVILY_API_KEY` | Yes | Web search. This is the only key the server pays for. |
| `CORS_ORIGINS` | Yes | Comma-separated frontend addresses allowed to call the API |
| `PUBLIC_BASE_URL` | Yes in production | The API's public address. Picture links in blogs point here. Default `http://127.0.0.1:8000`. |
| `ALLOW_REGISTRATION` | No | `true` to let anyone sign up (default `true`) |
| `MAX_RUNS_PER_DAY` | No | Blogs each user can start per day (default `5`) |
| `ACCESS_TOKEN_MINUTES` | No | How long a login lasts (default `60`) |
| `GOOGLE_CLIENT_ID` | No | OAuth client ID for Continue with Google. Empty hides the button. |

Frontend (`frontend/.env.local` locally, environment variables on Render):

| Variable | Description |
|---|---|
| `VITE_API_URL` | The backend address, e.g. `http://127.0.0.1:8000` |

There are **no AI model keys in `.env`.** Each user adds their own in the app.

---

## Bring your own AI key

Users set two models on the **Accounts** page:

| | Writing model | Image model |
|---|---|---|
| Needed? | **Required** to create blogs | **Optional.** Without it, blogs are text only. |
| Providers | Claude, Google Gemini, OpenAI, Cerebras | Google Gemini, OpenAI |
| Used for | Planning, research, writing, review | The pictures inside a blog |

- **The model list loads by itself** from the provider as soon as a key is pasted. You can also type a model ID.
- **Keys are checked before saving.** A writing key is tested with one tiny request; an image key draws one small test picture (a few cents).
- **One key can do both.** A Gemini or OpenAI writing key can also draw ("Use the same key as writing").
- **Delete any time.** Deleting a key removes it from the database immediately.
- **Usage and cost.** Every blog page shows total tokens, model calls, a per-stage breakdown and the pictures drawn. Costs are estimates from public prices, kept in `app/services/pricing.py`; models without a known price show "price unknown".

New users without a key are guided to add one right after the sample blogs. Anyone who skips that can add it at the top of the New blog page without losing what they have typed.

---

## Publishing

Users connect **their own** accounts on the Accounts page:

- **dev.to:** an API key from dev.to → Settings → Extensions. Posts arrive as drafts in your dev.to dashboard.
- **WordPress:** the site address, a username and an Application Password (Users → Profile → Application Passwords). The site must be public and use `https`. Posts arrive as drafts, and pictures are uploaded to the site's own media library.

Pictures are stored in the database and served from `PUBLIC_BASE_URL/images/<id>.png`, so they keep working after a redeploy and load on dev.to.

---

## Deploying

The live app runs on **Render** with a **Neon** Postgres database.

### Database (Neon)

1. Create a project on [neon.tech](https://neon.tech) and copy the connection string.
2. Change its start from `postgresql://` to `postgresql+psycopg://` and use it as `DATABASE_URL`.

### Backend (Render web service)

| Setting | Value |
|---|---|
| Runtime | Docker |
| Root directory | `blog_agent` |
| Environment | Every variable from [Configuration](#configuration). Set `PUBLIC_BASE_URL` to the service's own `https://….onrender.com` address and `CORS_ORIGINS` to the frontend address. |

The Docker image runs `alembic upgrade head` on every start, so database migrations apply automatically.

### Frontend (Render static site)

| Setting | Value |
|---|---|
| Root directory | `frontend` |
| Build command | `npm ci && npm run build` |
| Publish directory | `dist` |
| Environment | `VITE_API_URL` = the backend address, `NODE_VERSION` = `22` |
| Redirects/Rewrites | Rewrite `/*` to `/index.html` (so page refreshes work) |

Pushing to `main` redeploys both.

---

## API overview

Full, interactive documentation is at `/docs` on the running API. The main routes:

| Area | Routes |
|---|---|
| Auth | `POST /auth/register`, `POST /auth/login`, `POST /auth/google`, `GET /auth/me`, `GET /auth/config` |
| Blogs | `POST /runs`, `GET /runs`, `GET /runs/{id}`, `POST /runs/{id}/resume`, `POST /runs/{id}/retry`, `POST /runs/{id}/publish`, `GET /runs/{id}/files/{md\|html}`, `DELETE /runs/{id}` |
| AI keys | `GET/PUT/DELETE /me/ai`, `POST /me/ai/models`, `GET/PUT/DELETE /me/ai/image`, `POST /me/ai/image/models` |
| Publishing accounts | `GET /me/integrations`, `PUT /me/integrations/devto`, `PUT /me/integrations/wordpress`, `DELETE /me/integrations/{platform}` |
| Pictures | `GET /images/{id}.png` (public) |
| Health | `GET /health` |

---

## Testing

From `blog_agent/`:

```bash
pytest                              # full suite; no network or real keys needed
python -m scripts.predeploy_check   # checks settings and the database before a deploy
```

The tests use SQLite and fake providers, so they never spend money. To try a real model by hand, put the key in an environment variable (so it stays out of your shell history) and run:

```bash
# PowerShell:  $env:AI_KEY="..."      macOS / Linux:  export AI_KEY=...
python -m scripts.smoke_llm anthropic <model-id>
```

From `frontend/`:

```bash
npm run build    # type-check and build
npm run lint
```

---

## Security

- **User keys are encrypted at rest** with Fernet and never returned by the API; only the last four characters are shown.
- **Keys are removed from error messages** before they are stored or shown.
- **Keys travel in request headers,** never in URLs.
- **Model-written HTML is sanitized** with DOMPurify before it is displayed.
- **WordPress addresses must be public `https` sites.** Redirects are not followed, which blocks requests into private networks.
- **Rate limits** on sign-in, registration and every endpoint that calls a provider with a user's key.
- **Picture links use random 32-character IDs,** and a blog's pictures are deleted with it.
- `.env`, `.env.local` and `node_modules` are git-ignored. Keep it that way.

---

## Adding sample blogs

New users see sample blogs on first sign-in, and anyone can open them from the **Samples** menu. To add one, put a Markdown file in `frontend/src/samples/`:

```
frontend/src/samples/
├── 1-Solar.md
├── 2-TU_Reality.md
└── 3-Your_Topic.md
```

Files are shown in name order, so start each name with a number. The first `#` heading becomes the card title. No code changes are needed.

---

## Troubleshooting

| Problem | Fix |
|---|---|
| `ConnectionTimeout` or `PoolTimeout` when running `alembic`, `pytest` or the API | The local database is not running. Start Docker Desktop, then `docker compose up -d db`. |
| `ModuleNotFoundError: No module named 'app'` when running a script | Run scripts as modules from `blog_agent/`: `python -m scripts.predeploy_check` |
| `ERROR: file or directory not found: tests` | Run `pytest` from `blog_agent/`, not the repository root. |
| "Cannot reach the server" in the browser | Add the frontend address to `CORS_ORIGINS`. A 500 error can also look like this, so check the backend logs. |
| "Add your AI key first" | Add a writing model on the Accounts page. A paused blog continues when you click Continue. |
| Blog pictures missing on dev.to | Set `PUBLIC_BASE_URL` to the backend's public `https` address. |
| dev.to "Title is too long" | Titles are kept under 128 characters automatically. If you typed your own title, shorten it. |
| First request is very slow | Render's free plan sleeps when idle; wait up to a minute. |

---

Built by [Anjil Timsina](https://github.com/anjiltimsina).
