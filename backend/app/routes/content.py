import json
from pathlib import Path
from fastapi import APIRouter, HTTPException, Query
from typing import List, Optional
from pydantic import BaseModel

router = APIRouter(prefix="/content", tags=["content"])

# Path to crawler output
CONTENT_FILE = Path(__file__).parent.parent.parent.parent / "crawler" / "data" / "content.json"


class ContentResponse(BaseModel):
    id: int
    platform: str
    content_type: str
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


def load_content() -> dict:
    """Load content from JSON file."""
    if not CONTENT_FILE.exists():
        return {"items": [], "stats": {}}
    
    with open(CONTENT_FILE) as f:
        return json.load(f)


@router.get("/", response_model=List[ContentResponse])
async def get_content(
    platform: Optional[str] = Query(None),
    content_type: Optional[str] = Query(None),
    min_relevance: int = Query(0),
    limit: int = Query(100),
    offset: int = Query(0),
):
    """Get all content with optional filtering."""
    data = load_content()
    items = data.get("items", [])
    
    # Filter
    filtered = []
    for item in items:
        if item.get("relevance_score", 0) < min_relevance:
            continue
        if platform and item.get("platform") != platform:
            continue
        if content_type and item.get("content_type") != content_type:
            continue
        filtered.append(item)
    
    # Sort by relevance, then by date
    filtered.sort(
        key=lambda x: (x.get("relevance_score", 0), x.get("published_at", "")),
        reverse=True
    )
    
    # Paginate
    paginated = filtered[offset:offset + limit]
    
    # Add IDs (index-based since we're reading from JSON)
    return [
        ContentResponse(
            id=i + offset,
            platform=item.get("platform", ""),
            content_type=item.get("content_type", ""),
            external_id=item.get("external_id", ""),
            parent_id=item.get("parent_id"),
            title=item.get("title"),
            body=item.get("body"),
            author=item.get("author"),
            author_url=item.get("author_url"),
            url=item.get("url", ""),
            thumbnail_url=item.get("thumbnail_url"),
            score=item.get("score", 0),
            reply_count=item.get("reply_count", 0),
            view_count=item.get("view_count", 0),
            relevance_score=item.get("relevance_score", 0),
            relevance_reason=item.get("relevance_reason"),
            published_at=item.get("published_at")
        )
        for i, item in enumerate(paginated)
    ]


@router.get("/stats")
async def get_stats():
    """Get content statistics."""
    data = load_content()
    items = data.get("items", [])
    stats = data.get("stats", {})
    
    # Calculate from items if stats not in file
    if not stats:
        type_counts = {}
        platform_counts = {}
        
        for item in items:
            ct = item.get("content_type", "unknown")
            pl = item.get("platform", "unknown")
            type_counts[ct] = type_counts.get(ct, 0) + 1
            platform_counts[pl] = platform_counts.get(pl, 0) + 1
        
        return {
            "by_type": type_counts,
            "by_platform": platform_counts,
            "total": len(items)
        }
    
    return {
        "by_type": {
            "video": stats.get("youtube_videos", 0),
            "youtube_comment": stats.get("youtube_comments", 0),
            "post": stats.get("reddit_posts", 0),
            "reddit_comment": stats.get("reddit_comments", 0),
        },
        "by_platform": {
            "youtube": stats.get("youtube_videos", 0) + stats.get("youtube_comments", 0),
            "reddit": stats.get("reddit_posts", 0) + stats.get("reddit_comments", 0),
        },
        "total": data.get("total_items", len(items))
    }


@router.get("/item/{external_id}")
async def get_item_by_external_id(external_id: str):
    """Get a specific content item by external ID."""
    data = load_content()
    items = data.get("items", [])
    
    for i, item in enumerate(items):
        if item.get("external_id") == external_id:
            return ContentResponse(
                id=i,
                platform=item.get("platform", ""),
                content_type=item.get("content_type", ""),
                external_id=item.get("external_id", ""),
                parent_id=item.get("parent_id"),
                title=item.get("title"),
                body=item.get("body"),
                author=item.get("author"),
                author_url=item.get("author_url"),
                url=item.get("url", ""),
                thumbnail_url=item.get("thumbnail_url"),
                score=item.get("score", 0),
                reply_count=item.get("reply_count", 0),
                view_count=item.get("view_count", 0),
                relevance_score=item.get("relevance_score", 0),
                relevance_reason=item.get("relevance_reason"),
                published_at=item.get("published_at")
            )
    
    raise HTTPException(status_code=404, detail="Item not found")
