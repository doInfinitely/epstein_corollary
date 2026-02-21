#!/usr/bin/env python3
"""
Epstein Corollary Crawler

A command-line tool to crawl YouTube and Reddit for Epstein-related content.
Supports stop/resume functionality and outputs to JSON.

Usage:
    python crawler.py                    # Run full crawl
    python crawler.py --resume           # Resume interrupted crawl
    python crawler.py --platform youtube # Crawl only YouTube
    python crawler.py --platform reddit  # Crawl only Reddit
    python crawler.py --reset            # Clear progress and start fresh
"""

import os
import sys
import json
import signal
import asyncio
import argparse
from datetime import datetime
from pathlib import Path
from typing import Optional
from dataclasses import dataclass, asdict
import httpx

# Add parent to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from dotenv import load_dotenv

# Load environment variables
env_path = Path(__file__).parent.parent / ".env"
if env_path.exists():
    load_dotenv(env_path)

# ============================================================================
# Configuration
# ============================================================================

DATA_DIR = Path(__file__).parent / "data"
OUTPUT_FILE = DATA_DIR / "content.json"
PROGRESS_FILE = DATA_DIR / "progress.json"

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
YOUTUBE_API_KEY = os.getenv("YOUTUBE_API_KEY", "")
REDDIT_USER_AGENT = os.getenv("REDDIT_USER_AGENT", "EpsteinCorollary/1.0")

# Search queries for crawling
SEARCH_QUERIES = [
    "Jeffrey Epstein",
    "Jeffrey Epstein documents",
    "Epstein island",
    "Ghislaine Maxwell",
    "Epstein victim testimony",
    "Epstein flight logs",
    "Epstein client list",
    "Lolita Express",
]

# Keywords for relevance filtering
EPSTEIN_KEYWORDS = [
    "epstein", "jeffrey epstein", "ghislaine maxwell", "epstein island",
    "lolita express", "epstein list", "epstein documents", "epstein files",
    "epstein victim", "epstein associate", "maxwell trial", "epstein client"
]

# ============================================================================
# Data Classes
# ============================================================================

@dataclass
class ContentItem:
    platform: str  # youtube | reddit
    content_type: str  # video | youtube_comment | post | reddit_comment
    external_id: str
    parent_id: Optional[str]
    title: Optional[str]
    body: Optional[str]
    author: Optional[str]
    author_url: Optional[str]
    url: str
    thumbnail_url: Optional[str]
    score: int
    reply_count: int
    view_count: int
    relevance_score: int
    relevance_reason: Optional[str]
    published_at: Optional[str]
    crawled_at: str

    def to_dict(self):
        return asdict(self)


@dataclass 
class CrawlProgress:
    started_at: str
    last_updated: str
    completed_queries: list
    current_query: Optional[str]
    current_platform: Optional[str]
    youtube_videos_found: int
    youtube_comments_found: int
    reddit_posts_found: int
    reddit_comments_found: int
    total_items: int
    is_complete: bool

    def to_dict(self):
        return asdict(self)

    @classmethod
    def new(cls):
        now = datetime.utcnow().isoformat()
        return cls(
            started_at=now,
            last_updated=now,
            completed_queries=[],
            current_query=None,
            current_platform=None,
            youtube_videos_found=0,
            youtube_comments_found=0,
            reddit_posts_found=0,
            reddit_comments_found=0,
            total_items=0,
            is_complete=False
        )

    @classmethod
    def load(cls, path: Path):
        if path.exists():
            with open(path) as f:
                data = json.load(f)
                return cls(**data)
        return cls.new()

    def save(self, path: Path):
        self.last_updated = datetime.utcnow().isoformat()
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, 'w') as f:
            json.dump(self.to_dict(), f, indent=2)


# ============================================================================
# Relevance Checking
# ============================================================================

class RelevanceChecker:
    def __init__(self):
        self.client = None
        if OPENAI_API_KEY:
            try:
                from openai import OpenAI
                self.client = OpenAI(api_key=OPENAI_API_KEY)
            except ImportError:
                print("⚠ OpenAI library not installed, using keyword matching only")

    def keyword_match(self, text: str) -> bool:
        text_lower = text.lower()
        return any(kw in text_lower for kw in EPSTEIN_KEYWORDS)

    async def check_relevance(self, title: str, body: str = "") -> dict:
        """Check if content is relevant to Epstein topics."""
        combined = f"{title} {body}".strip()
        
        # Quick keyword check first
        if not self.keyword_match(combined):
            return {"is_relevant": False, "score": 0, "reason": "No keywords found"}

        # If no OpenAI, use keyword match result
        if not self.client:
            return {"is_relevant": True, "score": 75, "reason": "Keyword match"}

        # Use LLM for deeper analysis
        content = f"Title: {title}\n\nBody: {body[:1500]}" if body else f"Title: {title}"
        
        try:
            response = self.client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {
                        "role": "system",
                        "content": """Analyze if this content is relevant to Jeffrey Epstein.

Relevant topics:
- Jeffrey Epstein, his crimes, trials, death
- Ghislaine Maxwell
- Epstein's associates, clients, island visitors  
- Legal documents, court cases, victim testimonies
- Media coverage, documentaries

Return JSON: {"is_relevant": bool, "score": 0-100, "reason": "brief explanation"}

Be strict: conspiracy theories without Epstein mention are NOT relevant."""
                    },
                    {"role": "user", "content": content}
                ],
                response_format={"type": "json_object"},
                max_tokens=150
            )
            
            result = json.loads(response.choices[0].message.content)
            return {
                "is_relevant": result.get("is_relevant", False),
                "score": result.get("score", 0),
                "reason": result.get("reason", "")
            }
        except Exception as e:
            # Fallback to keyword on error
            return {"is_relevant": True, "score": 70, "reason": f"Keyword match (LLM error)"}


# ============================================================================
# YouTube Crawler
# ============================================================================

class YouTubeCrawler:
    def __init__(self, relevance: RelevanceChecker):
        self.relevance = relevance
        self.api_key = YOUTUBE_API_KEY

    async def search_videos(self, query: str, max_results: int = 50, days_limit: Optional[int] = None, on_item=None) -> list[ContentItem]:
        if not self.api_key:
            print("  ⚠ No YouTube API key, skipping YouTube search")
            return []

        print(f"  Searching YouTube for: {query}" + (f" (last {days_limit} days)" if days_limit else ""))
        videos = []

        async with httpx.AsyncClient(timeout=30) as client:
            try:
                params = {
                    "part": "snippet",
                    "q": query,
                    "type": "video",
                    "maxResults": max_results,
                    "key": self.api_key,
                    "order": "date" if days_limit else "relevance"
                }
                
                # Add date filter if days_limit specified
                if days_limit:
                    from datetime import timedelta
                    published_after = (datetime.utcnow() - timedelta(days=days_limit)).strftime("%Y-%m-%dT%H:%M:%SZ")
                    params["publishedAfter"] = published_after
                
                response = await client.get(
                    "https://www.googleapis.com/youtube/v3/search",
                    params=params
                )
                
                if response.status_code != 200:
                    print(f"  ⚠ YouTube API error: {response.status_code}")
                    return []

                data = response.json()
                
                for item in data.get("items", []):
                    snippet = item.get("snippet", {})
                    video_id = item.get("id", {}).get("videoId", "")
                    
                    if not video_id:
                        continue

                    title = snippet.get("title", "")
                    description = snippet.get("description", "")
                    
                    relevance = await self.relevance.check_relevance(title, description)
                    
                    if relevance["is_relevant"] and relevance["score"] >= 50:
                        video = ContentItem(
                            platform="youtube",
                            content_type="video",
                            external_id=video_id,
                            parent_id=None,
                            title=title,
                            body=description,
                            author=snippet.get("channelTitle", ""),
                            author_url=f"https://www.youtube.com/channel/{snippet.get('channelId', '')}",
                            url=f"https://www.youtube.com/watch?v={video_id}",
                            thumbnail_url=snippet.get("thumbnails", {}).get("high", {}).get("url"),
                            score=0,
                            reply_count=0,
                            view_count=0,
                            relevance_score=relevance["score"],
                            relevance_reason=relevance["reason"],
                            published_at=snippet.get("publishedAt"),
                            crawled_at=datetime.utcnow().isoformat()
                        )
                        videos.append(video)
                        if on_item:
                            on_item(video)
                        print(f"    ✓ Found: {title[:60]}...")

            except Exception as e:
                print(f"  ⚠ Error searching YouTube: {e}")

        return videos

    async def get_video_comments(self, video_id: str, max_results: int = 100, on_item=None) -> list[ContentItem]:
        if not self.api_key:
            return []

        comments = []

        async with httpx.AsyncClient(timeout=30) as client:
            try:
                response = await client.get(
                    "https://www.googleapis.com/youtube/v3/commentThreads",
                    params={
                        "part": "snippet",
                        "videoId": video_id,
                        "maxResults": max_results,
                        "key": self.api_key,
                        "order": "relevance"
                    }
                )
                
                if response.status_code != 200:
                    return []

                data = response.json()
                
                for item in data.get("items", []):
                    snippet = item.get("snippet", {}).get("topLevelComment", {}).get("snippet", {})
                    comment_id = item.get("id", "")
                    text = snippet.get("textDisplay", "")
                    
                    # Quick keyword filter for comments
                    if self.relevance.keyword_match(text):
                        comment = ContentItem(
                            platform="youtube",
                            content_type="youtube_comment",
                            external_id=comment_id,
                            parent_id=video_id,
                            title=None,
                            body=text,
                            author=snippet.get("authorDisplayName", ""),
                            author_url=snippet.get("authorChannelUrl", ""),
                            url=f"https://www.youtube.com/watch?v={video_id}&lc={comment_id}",
                            thumbnail_url=None,
                            score=snippet.get("likeCount", 0),
                            reply_count=0,
                            view_count=0,
                            relevance_score=70,
                            relevance_reason="Keyword match in comment",
                            published_at=snippet.get("publishedAt"),
                            crawled_at=datetime.utcnow().isoformat()
                        )
                        comments.append(comment)
                        if on_item:
                            on_item(comment)

            except Exception as e:
                pass  # Silently skip comment errors

        return comments


# ============================================================================
# Reddit Crawler
# ============================================================================

class RedditCrawler:
    def __init__(self, relevance: RelevanceChecker):
        self.relevance = relevance
        self.headers = {"User-Agent": REDDIT_USER_AGENT}

    async def search_posts(self, query: str, limit: int = 100, days_limit: Optional[int] = None, on_item=None) -> list[ContentItem]:
        print(f"  Searching Reddit for: {query}" + (f" (last {days_limit} days)" if days_limit else ""))
        posts = []

        # Map days to Reddit time filter
        time_filter = None
        if days_limit:
            if days_limit <= 1:
                time_filter = "day"
            elif days_limit <= 7:
                time_filter = "week"
            elif days_limit <= 30:
                time_filter = "month"
            elif days_limit <= 365:
                time_filter = "year"
            # else: all time (no filter)

        async with httpx.AsyncClient(timeout=30) as client:
            try:
                params = {"q": query, "limit": limit, "sort": "new" if days_limit else "relevance", "type": "link"}
                if time_filter:
                    params["t"] = time_filter
                
                response = await client.get(
                    "https://www.reddit.com/search.json",
                    params=params,
                    headers=self.headers
                )
                
                if response.status_code != 200:
                    print(f"  ⚠ Reddit API error: {response.status_code}")
                    return []

                data = response.json()
                
                # Calculate cutoff date for precise filtering
                from datetime import timedelta
                cutoff_timestamp = None
                if days_limit:
                    cutoff_timestamp = (datetime.utcnow() - timedelta(days=days_limit)).timestamp()
                
                for item in data.get("data", {}).get("children", []):
                    post_data = item.get("data", {})
                    post_id = post_data.get("id", "")
                    
                    if not post_id:
                        continue
                    
                    # Check date filter
                    created_utc = post_data.get("created_utc", 0)
                    if cutoff_timestamp and created_utc < cutoff_timestamp:
                        continue  # Skip posts older than the limit

                    title = post_data.get("title", "")
                    body = post_data.get("selftext", "")
                    
                    relevance = await self.relevance.check_relevance(title, body)
                    
                    if relevance["is_relevant"] and relevance["score"] >= 50:
                        thumbnail = post_data.get("thumbnail", "")
                        if thumbnail in ["self", "default", "nsfw", ""]:
                            thumbnail = None

                        published = None
                        if created_utc:
                            published = datetime.fromtimestamp(created_utc).isoformat()

                        post = ContentItem(
                            platform="reddit",
                            content_type="post",
                            external_id=post_id,
                            parent_id=None,
                            title=title,
                            body=body,
                            author=post_data.get("author", ""),
                            author_url=f"https://www.reddit.com/user/{post_data.get('author', '')}",
                            url=f"https://www.reddit.com{post_data.get('permalink', '')}",
                            thumbnail_url=thumbnail,
                            score=post_data.get("score", 0),
                            reply_count=post_data.get("num_comments", 0),
                            view_count=0,
                            relevance_score=relevance["score"],
                            relevance_reason=relevance["reason"],
                            published_at=published,
                            crawled_at=datetime.utcnow().isoformat()
                        )
                        posts.append(post)
                        if on_item:
                            on_item(post)
                        print(f"    ✓ Found: {title[:60]}...")

            except Exception as e:
                print(f"  ⚠ Error searching Reddit: {e}")

        # Rate limit
        await asyncio.sleep(1)
        return posts

    async def get_post_comments(self, post_id: str, subreddit: str = "", limit: int = 50, on_item=None) -> list[ContentItem]:
        comments = []
        
        # Extract subreddit from post URL if needed
        if not subreddit:
            return []

        async with httpx.AsyncClient(timeout=30) as client:
            try:
                response = await client.get(
                    f"https://www.reddit.com/r/{subreddit}/comments/{post_id}.json",
                    params={"limit": limit, "sort": "best"},
                    headers=self.headers
                )
                
                if response.status_code != 200:
                    return []

                data = response.json()
                
                if len(data) < 2:
                    return []

                def extract_comments(items):
                    result = []
                    for item in items:
                        if item.get("kind") != "t1":
                            continue
                        
                        comment_data = item.get("data", {})
                        comment_id = comment_data.get("id", "")
                        body = comment_data.get("body", "")
                        
                        if self.relevance.keyword_match(body):
                            published = None
                            if comment_data.get("created_utc"):
                                published = datetime.fromtimestamp(comment_data["created_utc"]).isoformat()

                            comment = ContentItem(
                                platform="reddit",
                                content_type="reddit_comment",
                                external_id=comment_id,
                                parent_id=post_id,
                                title=None,
                                body=body,
                                author=comment_data.get("author", ""),
                                author_url=f"https://www.reddit.com/user/{comment_data.get('author', '')}",
                                url=f"https://www.reddit.com{comment_data.get('permalink', '')}",
                                thumbnail_url=None,
                                score=comment_data.get("score", 0),
                                reply_count=0,
                                view_count=0,
                                relevance_score=70,
                                relevance_reason="Keyword match in comment",
                                published_at=published,
                                crawled_at=datetime.utcnow().isoformat()
                            )
                            result.append(comment)
                            if on_item:
                                on_item(comment)
                        
                        # Check nested replies
                        replies = comment_data.get("replies", {})
                        if isinstance(replies, dict):
                            reply_items = replies.get("data", {}).get("children", [])
                            result.extend(extract_comments(reply_items))
                    
                    return result

                comment_items = data[1].get("data", {}).get("children", [])
                comments = extract_comments(comment_items)

            except Exception as e:
                pass

        await asyncio.sleep(0.5)  # Rate limit
        return comments


# ============================================================================
# Main Crawler
# ============================================================================

class Crawler:
    def __init__(self, platform: Optional[str] = None, output_file: Path = OUTPUT_FILE, progress_file: Path = PROGRESS_FILE, days_limit: Optional[int] = None):
        self.platform = platform
        self.output_file = output_file
        self.progress_file = progress_file
        self.days_limit = days_limit
        self.relevance = RelevanceChecker()
        self.youtube = YouTubeCrawler(self.relevance)
        self.reddit = RedditCrawler(self.relevance)
        self.progress = CrawlProgress.new()
        self.content: dict[str, ContentItem] = {}
        self.should_stop = False

        # Setup signal handlers for graceful shutdown
        signal.signal(signal.SIGINT, self._handle_signal)
        signal.signal(signal.SIGTERM, self._handle_signal)

    def _handle_signal(self, signum, frame):
        print("\n\n⚠ Interrupt received, saving progress...")
        self.should_stop = True

    def load_state(self):
        """Load existing progress and content."""
        self.progress = CrawlProgress.load(self.progress_file)
        
        if self.output_file.exists():
            with open(self.output_file) as f:
                data = json.load(f)
                for item in data.get("items", []):
                    self.content[item["external_id"]] = ContentItem(**item)
        
        print(f"📂 Loaded {len(self.content)} existing items")
        if self.progress.completed_queries:
            print(f"   Completed queries: {len(self.progress.completed_queries)}/{len(SEARCH_QUERIES)}")

    def save_state(self):
        """Save progress and content to files."""
        self.output_file.parent.mkdir(parents=True, exist_ok=True)
        
        # Save content
        output = {
            "generated_at": datetime.utcnow().isoformat(),
            "total_items": len(self.content),
            "stats": {
                "youtube_videos": self.progress.youtube_videos_found,
                "youtube_comments": self.progress.youtube_comments_found,
                "reddit_posts": self.progress.reddit_posts_found,
                "reddit_comments": self.progress.reddit_comments_found,
            },
            "items": [item.to_dict() for item in self.content.values()]
        }
        
        with open(self.output_file, 'w') as f:
            json.dump(output, f, indent=2)
        
        # Save progress
        self.progress.total_items = len(self.content)
        self.progress.save(self.progress_file)
        
        print(f"💾 Saved {len(self.content)} items to {self.output_file}")

    def add_content(self, item: ContentItem):
        """Add or update content item."""
        if item.external_id not in self.content:
            self.content[item.external_id] = item
            
            # Update counts
            if item.content_type == "video":
                self.progress.youtube_videos_found += 1
            elif item.content_type == "youtube_comment":
                self.progress.youtube_comments_found += 1
            elif item.content_type == "post":
                self.progress.reddit_posts_found += 1
            elif item.content_type == "reddit_comment":
                self.progress.reddit_comments_found += 1

    async def crawl_youtube(self, query: str):
        """Crawl YouTube for a query."""
        if self.should_stop:
            return

        videos = await self.youtube.search_videos(query, days_limit=self.days_limit, on_item=self.add_content)
        
        for video in videos:
            if self.should_stop:
                break
            
            # Get comments for each video
            await self.youtube.get_video_comments(video.external_id, on_item=self.add_content)

    async def crawl_reddit(self, query: str):
        """Crawl Reddit for a query."""
        if self.should_stop:
            return

        posts = await self.reddit.search_posts(query, days_limit=self.days_limit, on_item=self.add_content)
        
        for post in posts:
            if self.should_stop:
                break
            
            # Extract subreddit from URL
            url_parts = post.url.split("/")
            if "r" in url_parts:
                idx = url_parts.index("r")
                if idx + 1 < len(url_parts):
                    subreddit = url_parts[idx + 1]
                    await self.reddit.get_post_comments(post.external_id, subreddit, on_item=self.add_content)

    async def run(self, resume: bool = False):
        """Run the crawler."""
        print("=" * 60)
        print("  EPSTEIN COROLLARY CRAWLER")
        print("=" * 60)
        print()

        if resume:
            self.load_state()
        elif not self.days_limit:
            # Only load existing content for deduplication if no date filter
            # (with date filter, we want fresh results only)
            if self.output_file.exists():
                with open(self.output_file) as f:
                    data = json.load(f)
                    for item in data.get("items", []):
                        self.content[item["external_id"]] = ContentItem(**item)
        else:
            print(f"📅 Starting fresh crawl (last {self.days_limit} days only)")

        queries_to_run = [q for q in SEARCH_QUERIES if q not in self.progress.completed_queries]
        
        if not queries_to_run:
            print("✅ All queries already completed!")
            self.progress.is_complete = True
            self.save_state()
            return

        print(f"📋 Queries to process: {len(queries_to_run)}")
        print(f"🔑 OpenAI: {'✓' if OPENAI_API_KEY else '✗ (keyword mode)'}")
        print(f"🔑 YouTube: {'✓' if YOUTUBE_API_KEY else '✗'}")
        if self.days_limit:
            print(f"📅 Date filter: last {self.days_limit} days")
        print()

        for i, query in enumerate(queries_to_run):
            if self.should_stop:
                break

            print(f"\n[{i+1}/{len(queries_to_run)}] Processing: {query}")
            print("-" * 40)
            
            self.progress.current_query = query

            # YouTube
            if self.platform in (None, "youtube"):
                self.progress.current_platform = "youtube"
                await self.crawl_youtube(query)

            # Reddit  
            if self.platform in (None, "reddit") and not self.should_stop:
                self.progress.current_platform = "reddit"
                await self.crawl_reddit(query)

            if not self.should_stop:
                self.progress.completed_queries.append(query)
            
            # Save after each query
            self.save_state()

        self.progress.current_query = None
        self.progress.current_platform = None
        
        if not self.should_stop:
            self.progress.is_complete = True
        
        self.save_state()

        print("\n" + "=" * 60)
        if self.should_stop:
            print("⏸  Crawl paused. Run with --resume to continue.")
        else:
            print("✅ Crawl complete!")
        print(f"   Videos: {self.progress.youtube_videos_found}")
        print(f"   YouTube Comments: {self.progress.youtube_comments_found}")
        print(f"   Reddit Posts: {self.progress.reddit_posts_found}")
        print(f"   Reddit Comments: {self.progress.reddit_comments_found}")
        print(f"   Total: {len(self.content)}")
        print("=" * 60)


# ============================================================================
# CLI
# ============================================================================

def main():
    parser = argparse.ArgumentParser(
        description="Crawl YouTube and Reddit for Epstein-related content"
    )
    parser.add_argument(
        "--resume", "-r",
        action="store_true",
        help="Resume an interrupted crawl"
    )
    parser.add_argument(
        "--platform", "-p",
        choices=["youtube", "reddit"],
        help="Crawl only a specific platform"
    )
    parser.add_argument(
        "--days", "-d",
        type=int,
        default=None,
        help="Only get results from the last N days (e.g., --days 7)"
    )
    parser.add_argument(
        "--reset",
        action="store_true",
        help="Clear progress and start fresh (keeps existing content)"
    )
    parser.add_argument(
        "--output", "-o",
        type=Path,
        default=None,
        help=f"Output file path (default: crawler/data/content.json)"
    )

    args = parser.parse_args()

    # Set output paths
    output_file = args.output if args.output else OUTPUT_FILE
    progress_file = output_file.parent / "progress.json"

    if args.reset and progress_file.exists():
        progress_file.unlink()
        print("🗑  Progress cleared")

    crawler = Crawler(
        platform=args.platform, 
        output_file=output_file, 
        progress_file=progress_file,
        days_limit=args.days
    )
    asyncio.run(crawler.run(resume=args.resume))


if __name__ == "__main__":
    main()
