# LearnAI RAG Chatbot

## Project layout

- `backend/` contains the FastAPI app, RAG query logic, and document ingestion command.
- `frontend/` contains the React/Vite chat interface.
- `data/` contains source `.txt` files for the knowledge base.
- `chroma_db/` is generated locally by ChromaDB and is ignored by Git.

## Setup

Create a Python environment, install `requirements.txt`, and install the frontend packages:

```sh
python3 -m venv venv
./venv/bin/python -m pip install -r requirements.txt
npm --prefix frontend install
```

Set `DEEPSEEK_API_KEY` in the root `.env` file. Redis caching is enabled by default at `redis://localhost:6379/0`; optional overrides are `REDIS_URL` and `REDIS_CACHE_TTL_SECONDS`. The app continues to work with Redis unavailable, but answers will not be cached.

On macOS or Linux, install/start Redis and then ingest documents and start the app:

```sh
./venv/bin/python -m backend.ingest
./start_project.sh
```

The API is available at `http://localhost:8000` and the frontend at `http://localhost:5173`.

## Deploy (Render backend + Vercel frontend)

1. Deploy the repository to GitHub, then create a Render **Web Service** from it with the repository root as the root directory:
   - Build command: `pip install -r requirements.txt`
   - Start command: `uvicorn backend.main:app --host 0.0.0.0 --port $PORT`
2. Add a persistent disk to the backend and mount it at `/opt/render/project/src/chroma_db`. Set these backend environment variables in Render:
   - `DEEPSEEK_API_KEY`: your DeepSeek API key
   - `REDIS_URL`: the private connection URL from your Redis service
   - `REDIS_CACHE_TTL_SECONDS`: `60` (or your preferred cache duration)
   - `HF_HOME`: `/opt/render/project/src/chroma_db/.huggingface`
   - `FRONTEND_ORIGINS`: your deployed Vercel URL, for example `https://your-app.vercel.app`
3. After the backend is deployed and the disk is mounted, open its Shell and run `python -m backend.ingest` once to populate ChromaDB and download the embedding model into the persistent disk.
4. Import the same GitHub repository into Vercel. Set the project root to `frontend`, framework to Vite, build command to `npm run build`, and output directory to `dist`.
5. Add `VITE_API_URL` to Vercel's environment variables, set to the public Render backend URL (without a trailing slash), then redeploy the frontend.

Keep API keys and service URLs in the hosting providers' environment-variable settings; never commit `.env`. The ChromaDB disk must remain attached across backend deploys, and the backend's public URL must be reachable from the browser.
