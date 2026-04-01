# HackerNews MongoDB Data Pipeline 🍃

**Author:** Felix Okello
**Email:** felixokello78@gmail.com
**GitHub:** https://github.com/felixokello

## Overview

This project demonstrates a professional **NoSQL document-store pipeline** using MongoDB.
It scrapes the **top 50 HackerNews stories** from the free public HackerNews API
using async concurrent HTTP requests, then stores and queries the data entirely in MongoDB —
showcasing the key differences between a NoSQL document store and a traditional SQL database.

## Why MongoDB? When to Use It

MongoDB stores data as **flexible JSON-like documents** instead of rigid table rows.
This is ideal for web scraping because each scraped item may have different fields
(some stories have a URL, Ask HN posts do not; comment counts vary; etc.).

| | Traditional SQL (SQLite/PostgreSQL) | MongoDB (NoSQL) |
|---|---|---|
| Data format | Rigid rows with fixed columns | Flexible JSON documents |
| Schema | Must be defined upfront | Schema-less, evolves with data |
| Best for | Structured, relational data | Variable, document-like data |
| Queries | SQL language | JSON-based query operators |
| Scaling | Vertical (bigger machine) | Horizontal (more machines) |

## MongoDB Concepts Demonstrated

- **Documents**: Each story is a JSON document `{title, url, author, score, ...}`
- **Collections**: The `stories` collection (like a SQL table, but schema-free)
- **Indexes**: Unique index on `story_id` for fast lookups and deduplication
- **Upsert**: Insert if new, update if exists — no duplicate documents
- **Aggregation Pipeline**: MongoDB's equivalent of SQL `GROUP BY` with `SUM`, `AVG`
- **Projection**: Select only specific fields from documents (like SQL `SELECT col1, col2`)
- **Query Operators**: `$gt` (greater than), `$ne` (not equal), `$sort`, `$limit`

## Architecture

```
HackerNews API (Free, No Auth)
       │
       ▼
  scraper.py               (asyncio + aiohttp: 50 concurrent requests)
       │
       ▼
  mongodb_handler.py       (pymongo: upsert documents, create index)
       │
       ▼
  MongoDB Database
  └── hackernews_db
      └── stories collection
          ├── {story_id, title, url, author, score, comment_count, ...}
          ├── {story_id, title, url, author, score, comment_count, ...}
          └── ... (50 documents)
```

## Project Structure

```
nosql_mongodb_pipeline/
├── pipeline.py          → Main script: scrape → save → query → report
├── scraper.py           → Async HackerNews API fetcher
├── mongodb_handler.py   → All MongoDB operations (CRUD + aggregation)
├── config.py            → Connection settings (reads from .env)
├── requirements.txt     → Python dependencies
├── .env.example         → Template for environment variables
└── .gitignore           → Excludes .env, __pycache__, etc.
```

## Installation & Setup

### Step 1: Install MongoDB Community Server (One-time setup)

1. Go to: https://www.mongodb.com/try/download/community
2. Select: **Version** = latest, **Platform** = Windows, **Package** = MSI
3. Click Download and run the `.msi` installer
4. During install: ✅ Check **"Install MongoDB as a Service"**
5. During install: ✅ Check **"Install MongoDB Compass"** (the visual GUI tool)
6. Click Finish — MongoDB is now running automatically in the background!

**Verify it works:**
```bash
# In your terminal, run:
mongosh
# You should see a MongoDB prompt. Type 'exit' to quit.
```

### Step 2: Install Python Dependencies

```bash
pip install -r requirements.txt
```

### Step 3: Set Up Environment File

```bash
# Copy the example file
copy .env.example .env
# The default settings work with a local MongoDB install — no changes needed!
```

### Step 4: Run the Pipeline

```bash
python pipeline.py
```

**Expected output:**
```
══════════════════════════════════════════════════════
  HackerNews → MongoDB Pipeline
══════════════════════════════════════════════════════

[*] Fetching top 50 HackerNews story IDs...
[+] Got 50 story IDs. Fetching details concurrently...
[+] Successfully fetched and cleaned 48 stories.

[*] Connecting to MongoDB...
[+] MongoDB connection successful!
[+] Using database: 'hackernews_db' | collection: 'stories'

[+] MongoDB Save Complete:
    → 48 new stories inserted
    → 0 existing stories updated

📊  COLLECTION STATISTICS
  Total Stories          : 48
  Stories With Url       : 41
  Ask Hn Posts           : 7
  Average Score          : 187.3

🏆  HIGH-SCORE STORIES (score > 100)
  [ 823] Some high-score story title here
         by author_name
...
```

## Viewing Your Data Visually

Open **MongoDB Compass** (installed with MongoDB):
1. Connect to: `mongodb://localhost:27017`
2. Click `hackernews_db` → `stories`
3. Browse all 50 documents, filter them, and inspect the JSON structure visually

---

## Switching to MongoDB Atlas (Cloud)

For production, replace the local URI with a free Atlas cloud connection:
```python
# In your .env file:
MONGO_URI=mongodb+srv://username:password@cluster.mongodb.net/?retryWrites=true&w=majority
```
No other code changes needed — pymongo works identically with local and cloud MongoDB.
