# OpenAI Status Monitor — Render Deployment

Polls the OpenAI status Atom feed and prints new incidents to the console.

## Files

| File | Purpose |
|------|---------|
| `monitor.py` | Main app — monitor thread + Flask health endpoint |
| `requirements.txt` | Python dependencies |
| `render.yaml` | Render deployment config |

## Deploy to Render (free)

### Option A — render.yaml (one-click)

1. Push this folder to a GitHub repo
2. Go to https://dashboard.render.com → **New → Blueprint**
3. Connect your GitHub repo — Render will auto-detect `render.yaml`
4. Click **Apply** — done

### Option B — manual

1. Push this folder to a GitHub repo
2. Go to https://dashboard.render.com → **New → Web Service**
3. Connect your GitHub repo
4. Fill in:
   - **Runtime:** Python
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `python monitor.py`
5. Click **Create Web Service**

## Viewing logs

In the Render dashboard, click your service → **Logs** tab.
New OpenAI incidents will appear like:

```
============================================================
[2025-11-03 14:32:00 UTC] Product: OpenAI API
Status:  Degraded performance - Chat Completions
Updated: 2025-11-03T14:30:00Z
============================================================
```

## Configuration

Change the poll interval via the `CHECK_INTERVAL` environment variable (default: 60 seconds).
Set it in Render under **Environment** tab or edit `render.yaml`.

## Adding more status feeds

Edit the `DEFAULT_FEEDS` dict in `monitor.py`:

```python
DEFAULT_FEEDS = {
    "OpenAI API":   "https://status.openai.com/history.atom",
    "Anthropic":    "https://status.anthropic.com/history.atom",
    "GitHub":       "https://www.githubstatus.com/history.atom",
}
```

## How it works

- A background thread polls each Atom feed every `CHECK_INTERVAL` seconds
- ETag / Last-Modified headers are used to avoid re-downloading unchanged feeds (efficient even at 100+ feeds)
- Seen entry IDs are tracked in memory — only **new** incidents are printed
- A minimal Flask endpoint (`GET /`) keeps Render's health checks satisfied so the free tier stays alive
