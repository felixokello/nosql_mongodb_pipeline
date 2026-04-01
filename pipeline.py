# Author: Felix Okello
# Email: felixokello78@gmail.com
# GitHub: https://github.com/felixokello

"""
Main pipeline orchestrator for the HackerNews MongoDB Project.

Run this script AFTER MongoDB is installed and running:
    python pipeline.py

What it does:
  1. Scrapes the top 50 HackerNews stories using async HTTP requests.
  2. Saves all stories to MongoDB with upsert logic (no duplicates).
  3. Runs 4 different queries to demonstrate MongoDB's power.
  4. Prints a beautiful summary report to the terminal.
"""

import asyncio
from scraper import fetch_top_stories
from mongodb_handler import MongoDBHandler


def print_separator(title: str):
    width = 60
    print("\n" + "━" * width)
    print(f"  {title}")
    print("━" * width)


def run_pipeline():
    """Full pipeline: scrape → store → query → report."""

    print("=" * 60)
    print("  HackerNews → MongoDB Pipeline")
    print("  Demonstrating NoSQL Document Store Concepts")
    print("=" * 60 + "\n")

    # ── Phase 1: Scrape HackerNews ────────────────────────────────────────────

    print_separator("PHASE 1: Scraping HackerNews API")

    stories = asyncio.run(fetch_top_stories())

    if not stories:
        print("[!] No stories were fetched. Exiting.")
        return

    # ── Phase 2: Save to MongoDB ──────────────────────────────────────────────

    print_separator("PHASE 2: Saving to MongoDB")

    db = MongoDBHandler()
    try:
        db.connect()
        db.save_stories(stories)

        # ── Phase 3: Run Queries and Show Results ─────────────────────────────

        print_separator("PHASE 3: Running MongoDB Queries")

        # ── Query 1: Collection Statistics ───────────────────────────────────
        print("\n📊  COLLECTION STATISTICS")
        print("-" * 40)
        stats = db.get_collection_stats()
        for key, value in stats.items():
            print(f"  {key.replace('_', ' ').title():<25}: {value}")

        # ── Query 2: High-Score Stories ────────────────────────────────────
        print("\n\n🏆  HIGH-SCORE STORIES  (score > 100)")
        print("-" * 40)
        high_scorers = db.find_high_score_stories(min_score=100)
        if high_scorers:
            for story in high_scorers[:5]:
                print(f"  [{story['score']:>4}] {story['title'][:55]}")
                print(f"         by {story['author']}")
        else:
            print("  No stories with score > 100 found yet.")

        # ── Query 3: Top Authors by Total Score (Aggregation) ─────────────
        print("\n\n✍️   TOP 5 AUTHORS BY TOTAL SCORE  (Aggregation Pipeline)")
        print("-" * 40)
        top_authors = db.get_top_authors_by_score(limit=5)
        if top_authors:
            print(f"  {'Author':<20} {'Total Score':>12} {'Stories':>8} {'Avg Score':>10}")
            print(f"  {'-'*20} {'-'*12} {'-'*8} {'-'*10}")
            for author in top_authors:
                print(
                    f"  {author['author']:<20} "
                    f"{author['total_score']:>12} "
                    f"{author['stories_posted']:>8} "
                    f"{author['avg_score']:>10}"
                )

        # ── Query 4: Most Discussed Stories ───────────────────────────────
        print("\n\n💬  TOP 5 MOST DISCUSSED STORIES")
        print("-" * 40)
        most_discussed = db.get_most_discussed_stories(limit=5)
        if most_discussed:
            for story in most_discussed:
                print(f"  [{story['comment_count']:>4} comments] {story['title'][:50]}")

        # ── Query 5: Story Type Breakdown ─────────────────────────────────
        print("\n\n📂  STORY TYPE BREAKDOWN  (Group By)")
        print("-" * 40)
        type_counts = db.count_stories_by_type()
        for item in type_counts:
            print(f"  {item['story_type']:<12}: {item['count']} stories")

        print_separator("PIPELINE COMPLETE ✅")
        print(f"\n  ✔ {len(stories)} stories scraped from HackerNews")
        print(f"  ✔ All stories saved/updated in MongoDB")
        print(f"  ✔ 5 different queries executed successfully")
        print(f"\n  📂 Database: hackernews_db")
        print(f"  📋 Collection: stories")
        print(f"  🔍 Open MongoDB Compass to browse your data visually!\n")

    except Exception as e:
        print(f"\n[!] Pipeline error: {e}")
        print("\n  Is MongoDB running? Start it with:")
        print("  → Press Win+R, type 'services.msc', find 'MongoDB Server', click Start")
        print("  → OR run in terminal: net start MongoDB\n")
    finally:
        db.disconnect()


if __name__ == "__main__":
    run_pipeline()
