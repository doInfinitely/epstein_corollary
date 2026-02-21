import json
from pathlib import Path
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel
from ..database import get_db
from ..services import youtube_service, reddit_service

router = APIRouter(prefix="/reply", tags=["reply"])

# Path to crawler output
CONTENT_FILE = Path(__file__).parent.parent.parent.parent / "crawler" / "data" / "content.json"


class ReplyRequest(BaseModel):
    external_id: str
    text: str


class ReplyResponse(BaseModel):
    success: bool
    message: str
    reply_url: str | None = None


def load_content() -> list:
    """Load content from JSON file."""
    if not CONTENT_FILE.exists():
        return []
    with open(CONTENT_FILE) as f:
        return json.load(f).get("items", [])


@router.post("/", response_model=ReplyResponse)
async def reply_to_content(
    request: ReplyRequest,
    db: AsyncSession = Depends(get_db)
):
    """Reply to a piece of content (video, post, or comment)."""
    # Find the content item
    items = load_content()
    content = None
    for item in items:
        if item.get("external_id") == request.external_id:
            content = item
            break
    
    if not content:
        raise HTTPException(status_code=404, detail="Content not found")
    
    content_type = content.get("content_type")
    
    try:
        if content_type == "video":
            # Comment on YouTube video
            response = await youtube_service.post_comment(
                db, content["external_id"], request.text
            )
            comment_id = response.get("id", "")
            return ReplyResponse(
                success=True,
                message="Comment posted successfully",
                reply_url=f"https://www.youtube.com/watch?v={content['external_id']}&lc={comment_id}"
            )
        
        elif content_type == "youtube_comment":
            # Reply to YouTube comment
            response = await youtube_service.reply_to_comment(
                db, content["external_id"], request.text
            )
            comment_id = response.get("id", "")
            return ReplyResponse(
                success=True,
                message="Reply posted successfully",
                reply_url=f"https://www.youtube.com/watch?v={content.get('parent_id')}&lc={comment_id}"
            )
        
        elif content_type == "post":
            # Comment on Reddit post
            fullname = f"t3_{content['external_id']}"
            response = await reddit_service.post_comment(db, fullname, request.text)
            return ReplyResponse(
                success=True,
                message="Comment posted successfully",
                reply_url=content.get("url")
            )
        
        elif content_type == "reddit_comment":
            # Reply to Reddit comment
            fullname = f"t1_{content['external_id']}"
            response = await reddit_service.post_comment(db, fullname, request.text)
            return ReplyResponse(
                success=True,
                message="Reply posted successfully",
                reply_url=content.get("url")
            )
        
        else:
            raise HTTPException(status_code=400, detail="Unknown content type")
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
