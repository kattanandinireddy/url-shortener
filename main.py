import random
import string
import sqlite3
import redis
from fastapi import FastAPI, HTTPException
from fastapi.responses import RedirectResponse, HTMLResponse
from pydantic import BaseModel, HttpUrl

app = FastAPI()

DB_PATH = "urls.db"
cache = redis.Redis(
    host="127.0.0.1", port=6379, decode_responses=True,
    socket_connect_timeout=1, socket_timeout=1,
)

def get_db():
    return sqlite3.connect(DB_PATH, timeout=5.0)

def init_db():
    conn = get_db()
    try:
        conn.execute("CREATE TABLE IF NOT EXISTS urls (code TEXT PRIMARY KEY, original_url TEXT)")
        conn.execute("DELETE FROM urls WHERE rowid NOT IN (SELECT MIN(rowid) FROM urls GROUP BY RTRIM(original_url, '/'))")
        conn.execute("UPDATE urls SET original_url = RTRIM(original_url, '/')")
        conn.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_unique_original_url ON urls(original_url)")
        conn.commit()
    finally:
        conn.close()

init_db()

class URLRequest(BaseModel):
    url: HttpUrl

@app.get("/", response_class=HTMLResponse)
def home():
    return """
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>URL Shortener</title>
        <style>
            body { font-family: system-ui, sans-serif; max-width: 650px; margin: 60px auto; padding: 0 20px; background: #0f172a; color: #f8fafc; }
            h1 { margin-bottom: 8px; }
            p { color: #94a3b8; margin-bottom: 24px; }
            .row { display: flex; gap: 10px; }
            input { flex: 1; padding: 12px; border-radius: 8px; border: 1px solid #334155; background: #1e293b; color: white; font-size: 16px; }
            button { padding: 12px 20px; border-radius: 8px; border: none; background: #3b82f6; color: white; font-weight: 600; cursor: pointer; font-size: 16px; }
            button:hover { background: #2563eb; }
            .card { margin-top: 24px; padding: 16px; border-radius: 8px; background: #1e293b; border: 1px solid #334155; display: none; }
            .history { margin-top: 32px; }
            .item { padding: 12px; border-radius: 8px; background: #1e293b; border: 1px solid #334155; margin-bottom: 10px; display: flex; justify-content: space-between; align-items: center; gap: 12px; }
            .orig { color: #94a3b8; font-size: 13px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; max-width: 340px; }
            a { color: #38bdf8; text-decoration: none; font-weight: 600; }
            .error { color: #f87171; margin-top: 12px; }
            .badge { background: #0f172a; padding: 4px 10px; border-radius: 999px; font-size: 13px; color: #10b981; border: 1px solid #334155; }
        </style>
    </head>
    <body>
        <h1>Shorten a Link</h1>
        <p>FastAPI + SQLite (Indexed) + Redis Cache-Aside</p>

        <div class="row">
            <input type="text" id="urlInput" placeholder="https://example.com/very/long/url" />
            <button onclick="shortenUrl()">Shorten</button>
        </div>
        <div id="errorMsg" class="error"></div>

        <div id="resultCard" class="card">
            <div><strong>Active Short URL:</strong> <a id="shortLink" href="#" target="_blank"></a></div>
        </div>

        <div class="history">
            <h3>Recent Links</h3>
            <div id="linksList"></div>
        </div>

        <script>
            async function loadLinks() {
                const res = await fetch("/links");
                if (!res.ok) return;
                const items = await res.json();
                const listEl = document.getElementById("linksList");
                listEl.innerHTML = "";
                for (const item of items) {
                    const row = document.createElement("div");
                    row.className = "item";

                    const link = document.createElement("a");
                    link.href = `/${encodeURIComponent(item.code)}`;
                    link.target = "_blank";
                    link.textContent = `${window.location.origin}/${item.code}`;
                    link.onclick = () => setTimeout(loadLinks, 500);

                    const orig = document.createElement("div");
                    orig.className = "orig";
                    orig.textContent = item.original_url;

                    const left = document.createElement("div");
                    left.append(link, orig);

                    const badge = document.createElement("span");
                    badge.className = "badge";
                    badge.textContent = `${item.clicks} clicks`;

                    row.append(left, badge);
                    listEl.append(row);
                }
            }

            async function shortenUrl() {
                const url = document.getElementById("urlInput").value.trim();
                const errorMsg = document.getElementById("errorMsg");
                const resultCard = document.getElementById("resultCard");
                errorMsg.textContent = "";

                const res = await fetch("/shorten", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({ url })
                });

                const data = await res.json();
                if (!res.ok) {
                    errorMsg.textContent = "Please enter a valid URL starting with http:// or https://";
                    resultCard.style.display = "none";
                    return;
                }

                const fullShortUrl = `${window.location.origin}/${data.code}`;
                const linkEl = document.getElementById("shortLink");
                linkEl.href = fullShortUrl;
                linkEl.textContent = fullShortUrl;
                resultCard.style.display = "block";
                loadLinks();
            }

            loadLinks();
        </script>
    </body>
    </html>
    """

def generate_code(length=6):
    chars = string.ascii_letters + string.digits
    return "".join(random.choices(chars, k=length))

@app.post("/shorten")
def shorten(payload: URLRequest):
    original_url = str(payload.url).rstrip("/")
    conn = get_db()
    try:
        row = conn.execute("SELECT code FROM urls WHERE original_url = ?", (original_url,)).fetchone()
        if row:
            return {"code": row[0], "original_url": original_url}

        while True:
            code = generate_code()
            try:
                conn.execute("INSERT INTO urls (code, original_url) VALUES (?, ?)", (code, original_url))
                conn.commit()
                return {"code": code, "original_url": original_url}
            except sqlite3.IntegrityError as e:
                if "original_url" in str(e):
                    row = conn.execute("SELECT code FROM urls WHERE original_url = ?", (original_url,)).fetchone()
                    if row:
                        return {"code": row[0], "original_url": original_url}
                if "code" in str(e):
                    continue
                raise
    finally:
        conn.close()

@app.get("/links")
def list_links():
    
    conn = get_db()
    try:
        rows = conn.execute(
            "SELECT code, original_url FROM urls ORDER BY rowid DESC LIMIT 10"
        ).fetchall()
    finally:
        conn.close()
    results = []
    for code, original_url in rows:
        clicks = 0
        try:
            cached_clicks = cache.get(f"clicks:{code}")
            if cached_clicks:
                clicks = int(cached_clicks)
        except redis.RedisError:
            pass
        results.append({"code": code, "original_url": original_url, "clicks": clicks})
    return results

@app.get("/stats/{code}")
def get_stats(code: str):
    conn = get_db()
    try:
        result = conn.execute(
            "SELECT original_url FROM urls WHERE code = ?",
            (code,)
        ).fetchone()
    finally:
        conn.close()

    if not result:
        raise HTTPException(status_code=404, detail="URL not found")

    clicks = 0
    try:
        cached_clicks = cache.get(f"clicks:{code}")
        if cached_clicks:
            clicks = int(cached_clicks)
    except redis.RedisError:
        pass

    return {
        "code": code,
        "original_url": result[0],
        "clicks": clicks
    }

@app.get("/{code}")
def get_url(code: str):
    # 1. Check Redis cache first (with graceful fallback if Redis is down)
    try:
        cached_url = cache.get(code)
        if cached_url:
            cache.incr(f"clicks:{code}")
            return RedirectResponse(url=cached_url, status_code=302, headers={"Cache-Control": "private, no-store"})
    except redis.RedisError:
        pass

    # 2. Cache miss -> fetch from SQLite database
    conn = get_db()
    try:
        result = conn.execute(
            "SELECT original_url FROM urls WHERE code = ?",
            (code,)
        ).fetchone()
    finally:
        conn.close()
    if not result:
        raise HTTPException(status_code=404, detail="URL not found")

    original_url = result[0]

    # 3. Store URL in Redis (1-hour TTL) and increment click counter
    try:
        cache.setex(code, 3600, original_url)
        cache.incr(f"clicks:{code}")
    except redis.RedisError:
        pass
    return RedirectResponse(url=original_url, status_code=302, headers={"Cache-Control": "private, no-store"})