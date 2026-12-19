# URL Shortener

A simple web app that turns long links into short 6-character links. Built with Python, FastAPI, SQLite, and Redis.

## What It Does
- Accepts only valid http:// and https:// links and creates a 6-character short code.
- Returns the same short code if you submit the same link again (ignoring a trailing /).
- Stores links in SQLite and keeps recent ones in Redis for 1 hour for faster redirects.
- Keeps working from SQLite if Redis is turned off.
- Stops the browser from saving the redirect so every click is counted.
- Shows saved links as plain text instead of HTML so pasted code cannot run.

## Note
- Click counts are stored only in Redis, so they reset if Redis restarts.

## Run Locally

    pip install -r requirements.txt
    uvicorn main:app --reload

Open http://127.0.0.1:8000 in your browser.

On Windows, if python opens the Microsoft Store, use:

    py -m pip install -r requirements.txt
    py -m uvicorn main:app --reload

Previously ran on an AWS EC2 Ubuntu server; set up here to run locally.
