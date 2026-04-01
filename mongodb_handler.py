# Author: Felix Okello
# Email: felixokello78@gmail.com
# GitHub: https://github.com/felixokello

from pymongo import MongoClient, ASCENDING, DESCENDING
from pymongo.errors import ConnectionFailure, BulkWriteError
from config import MONGO_URI, MONGO_DB_NAME
from datetime import datetime, timezone


class MongoDBHandler:
    """
    Manages all interactions with the MongoDB database for the HackerNews pipeline.

    MongoDB Concepts Demonstrated:
      - Collections (equivalent to SQL "tables", but schema-less)
      - Documents (equivalent to SQL "rows", but flexible JSON objects)
      - Indexes (for fast queries and deduplication)
      - Upserts (insert if new, update if exists)
      - Aggregation Pipeline (MongoDB's powerful data analysis framework)
    """

    def __init__(self):
        self.client = None
        self.db     = None
        self.collection = None

    # ── Connection ─────────────────────────────────────────────────────────────

    def connect(self):
        """
        Opens a connection to MongoDB.
        Uses a 5-second timeout so it fails fast with a helpful message
        instead of hanging forever if MongoDB is not running.
        """
        print("[*] Connecting to MongoDB...")
        self.client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)

        # This command actually triggers the connection attempt
        self.client.admin.command("ping")
        print("[+] MongoDB connection successful!")

        # Get (or create) the database and collection
        self.db         = self.client[MONGO_DB_NAME]
        self.collection = self.db["stories"]

        # Create a unique index on story_id to prevent duplicate inserts
        self.collection.create_index(
            [("story_id", ASCENDING)],
            unique=True,
            name="story_id_unique_idx"
        )
        print(f"[+] Using database: '{MONGO_DB_NAME}' | collection: 'stories'\n")

    def disconnect(self):
        if self.client:
            self.client.close()
            print("[*] MongoDB connection closed.")

    # ── Write Operations ────────────────────────────────────────────────────────

    def save_stories(self, stories: list[dict]) -> int:
        """
        Saves a list of story documents to MongoDB using UPSERT logic.

        UPSERT = UPDATE if document exists, INSERT if it does not.
        This means running the pipeline twice won't create duplicates —
        it will simply update the existing documents with fresh scores/comments.

        Returns the number of new documents inserted.
        """
        if not stories:
            print("[!] No stories to save.")
            return 0

        inserted_count  = 0
        modified_count  = 0

        for story in stories:
            story["pipeline_updated_at"] = datetime.now(timezone.utc)

            result = self.collection.update_one(
                {"story_id": story["story_id"]},  # FILTER: find by story_id
                {"$set": story},                   # UPDATE: set all fields
                upsert=True                        # INSERT if not found
            )

            if result.upserted_id:
                inserted_count += 1
            else:
                modified_count += 1

        print(f"[+] MongoDB Save Complete:")
        print(f"    → {inserted_count} new stories inserted")
        print(f"    → {modified_count} existing stories updated\n")
        return inserted_count

    # ── Read / Query Operations ─────────────────────────────────────────────────

    def find_high_score_stories(self, min_score: int = 100) -> list[dict]:
        """
        Query: Find all stories with a score greater than min_score.
        Sorted by score descending (highest first).

        MongoDB filter syntax:
          {"score": {"$gt": 100}}  →  WHERE score > 100  (in SQL)
        """
        cursor = self.collection.find(
            {"score": {"$gt": min_score}},
            {"_id": 0, "title": 1, "author": 1, "score": 1, "url": 1}  # Projection: only these fields
        ).sort("score", DESCENDING)

        return list(cursor)

    def find_stories_by_author(self, author: str) -> list[dict]:
        """
        Query: Find all stories posted by a specific author.
        MongoDB field matching: exact string equality.
        """
        cursor = self.collection.find(
            {"author": author},
            {"_id": 0, "title": 1, "score": 1, "comment_count": 1}
        )
        return list(cursor)

    def count_stories_by_type(self) -> list[dict]:
        """
        Aggregation Pipeline: Count how many stories exist for each story_type.

        MongoDB Aggregation is like SQL GROUP BY but more powerful.
        Each step in the pipeline transforms the data:
          $group  → Group documents by a field and compute aggregates
          $sort   → Sort the result

        SQL equivalent:
          SELECT story_type, COUNT(*) as count
          FROM stories
          GROUP BY story_type
          ORDER BY count DESC
        """
        pipeline = [
            {"$group": {
                "_id":   "$story_type",      # Group BY story_type
                "count": {"$sum": 1}         # COUNT(*)
            }},
            {"$sort": {"count": DESCENDING}},
            {"$project": {
                "_id": 0,
                "story_type": "$_id",
                "count": 1
            }}
        ]
        return list(self.collection.aggregate(pipeline))

    def get_top_authors_by_score(self, limit: int = 5) -> list[dict]:
        """
        Aggregation Pipeline: Find the top authors by their total combined score.

        SQL equivalent:
          SELECT author, SUM(score) AS total_score, COUNT(*) AS stories_posted
          FROM stories
          GROUP BY author
          ORDER BY total_score DESC
          LIMIT 5
        """
        pipeline = [
            {"$group": {
                "_id":           "$author",
                "total_score":   {"$sum": "$score"},         # SUM(score)
                "stories_posted":{"$sum": 1},                # COUNT(*)
                "avg_score":     {"$avg": "$score"},         # AVG(score)
            }},
            {"$sort": {"total_score": DESCENDING}},
            {"$limit": limit},
            {"$project": {
                "_id": 0,
                "author":         "$_id",
                "total_score":    1,
                "stories_posted": 1,
                "avg_score":      {"$round": ["$avg_score", 1]}
            }}
        ]
        return list(self.collection.aggregate(pipeline))

    def get_most_discussed_stories(self, limit: int = 5) -> list[dict]:
        """
        Query: Find the stories with the most comments.
        Shows MongoDB sorting on a numeric field.
        """
        cursor = self.collection.find(
            {},
            {"_id": 0, "title": 1, "author": 1, "comment_count": 1, "score": 1}
        ).sort("comment_count", DESCENDING).limit(limit)
        return list(cursor)

    def get_collection_stats(self) -> dict:
        """Returns basic statistics about the collection."""
        total     = self.collection.count_documents({})
        with_url  = self.collection.count_documents({"url": {"$ne": ""}})
        ask_hn    = self.collection.count_documents({"url": ""})
        avg_score = list(self.collection.aggregate([
            {"$group": {"_id": None, "avg": {"$avg": "$score"}}}
        ]))
        avg = round(avg_score[0]["avg"], 1) if avg_score else 0

        return {
            "total_stories":    total,
            "stories_with_url": with_url,
            "ask_hn_posts":     ask_hn,
            "average_score":    avg
        }
