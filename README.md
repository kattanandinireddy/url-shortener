# URL Shortener

A simple URL shortener built with FastAPI, SQLite, and Redis.

## What It Does
- Converts valid `http://` and `https://` URLs into 6-character Base62 short codes (rejects unsafe schemes like `javascript:`).
- Returns the same short code for duplicate URLs (ignoring trailing `/`) using a unique SQLite index.
- Uses Redis cache-aside with a 1-hour TTL for fast lookups and click counting, falling back to SQLite if Redis is down.
- Redirects with `302` and `Cache-Control: private, no-store` so browsers do not skip click tracking.
- Opens a fresh SQLite connection per request and renders links with `textContent` instead of `innerHTML` to prevent XSS.

## Known Trade-off
- Click counts live in Redis only, so they reset if Redis restarts or drops keys.

## Run Locally
```bash
pip install -r requirements.txt
uvicorn main:app --reload

@'
# URL Shortener

A simple URL shortener built with FastAPI, SQLite, and Redis.

## What It Does
- Converts valid http:// and https:// URLs into 6-character Base62 short codes (rejects unsafe schemes like javascript:).
- Returns the same short code for duplicate URLs (ignoring trailing /) using a unique SQLite index.
- Uses Redis cache-aside with a 1-hour TTL for fast lookups and click counting, falling back to SQLite if Redis is down.
- Redirects with 302 and Cache-Control: private, no-store so browsers do not skip click tracking.
- Opens a fresh SQLite connection per request and renders links with textContent instead of innerHTML to prevent XSS.

## Known Trade-off
- Click counts live in Redis only, so they reset if Redis restarts or drops keys.

## Run Locally

    pip install -r requirements.txt
    uvicorn main:app --reload

Open http://127.0.0.1:8000 in your browser. On Windows, if python opens the Microsoft Store shortcut, use:

    py -m pip install -r requirements.txt
    py -m uvicorn main:app --reload

Previously deployed on an AWS EC2 Ubuntu instance; configured here for local setup.
