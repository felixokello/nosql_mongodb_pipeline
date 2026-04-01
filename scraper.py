# Author: Felix Okello
# Email: felixokello78@gmail.com
# GitHub: https://github.com/felixokello

import asyncio
import aiohttp
from config import HN_TOP_STORIES_URL, HN_ITEM_URL, STORIES_TO_FETCH, CONCURRENCY_LIMIT


async def fetch_json(session: aiohttp.ClientSession, url: str, semaphore: asyncio.Semaphore):
    """Fetch a single URL and return parsed JSON. Returns None on failure."""
    async with semaphore:
        try:
            async with session.get(url, timeout=aiohttp.ClientTimeout(total=10)) as resp:
                if resp.status == 200:
                    return await resp.json()
        except Exception as e:
            print(f"    [!] Failed to fetch {url}: {e}")
    return None


async def fetch_top_stories() -> list[dict]:
    """
    Fetches the top N HackerNews stories concurrently using asyncio.

    Pipeline:
      1. Fetch the list of top story IDs from the HN API.
      2. Concurrently fetch the details of each story (title, url, score, etc.).
      3. Filter out any deleted/dead stories with no title.
      4. Return a clean list of story dictionaries.
    """
    semaphore = asyncio.Semaphore(CONCURRENCY_LIMIT)

    async with aiohttp.ClientSession() as session:

        # ── Step 1: Get top story IDs ─────────────────────────────────────────
        print(f"[*] Fetching top {STORIES_TO_FETCH} HackerNews story IDs...")
        all_ids = await fetch_json(session, HN_TOP_STORIES_URL, semaphore)

        if not all_ids:
            print("[!] Could not fetch story IDs. Check your internet connection.")
            return []

        top_ids = all_ids[:STORIES_TO_FETCH]
        print(f"[+] Got {len(top_ids)} story IDs. Fetching details concurrently...")

        # ── Step 2: Fetch each story's details concurrently ───────────────────
        tasks = [
            fetch_json(session, HN_ITEM_URL.format(story_id), semaphore)
            for story_id in top_ids
        ]
        raw_results = await asyncio.gather(*tasks)

    # ── Step 3: Clean and shape the data ─────────────────────────────────────
    stories = []
    for item in raw_results:
        if not item or not item.get("title"):
            continue  # Skip deleted/dead stories

        stories.append({
            "story_id":     item.get("id"),
            "title":        item.get("title", ""),
            "url":          item.get("url", ""),         # 'Ask HN' posts have no URL
            "author":       item.get("by", "unknown"),
            "score":        item.get("score", 0),
            "comment_count":len(item.get("kids", [])),   # kids = comment IDs list
            "story_type":   item.get("type", "story"),
            "fetched_at":   item.get("time"),            # Unix timestamp from HN
        })

    print(f"[+] Successfully fetched and cleaned {len(stories)} stories.\n")
    return stories


if __name__ == "__main__":
    # Quick standalone test
    stories = asyncio.run(fetch_top_stories())
    if stories:
        print(f"Sample story: {stories[0]}")
