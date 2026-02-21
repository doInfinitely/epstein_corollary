from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import RedirectResponse
from sqlalchemy.ext.asyncio import AsyncSession
from ..database import get_db
from ..services import youtube_service, reddit_service

router = APIRouter(prefix="/auth", tags=["auth"])


# YouTube OAuth
@router.get("/youtube")
async def youtube_auth():
    """Redirect to YouTube OAuth."""
    url = youtube_service.get_auth_url(state="youtube_connect")
    return RedirectResponse(url=url)


@router.get("/youtube/callback")
async def youtube_callback(
    code: str = Query(...),
    state: str = Query(None),
    db: AsyncSession = Depends(get_db)
):
    """Handle YouTube OAuth callback."""
    try:
        tokens = await youtube_service.exchange_code(code)
        user_info = await youtube_service.get_user_info(tokens["access_token"])
        await youtube_service.save_account(db, tokens, user_info)
        
        # Redirect to frontend with success
        return RedirectResponse(url="http://localhost:5173/?youtube=connected")
    except Exception as e:
        return RedirectResponse(url=f"http://localhost:5173/?youtube=error&message={str(e)}")


# Reddit OAuth
@router.get("/reddit")
async def reddit_auth():
    """Redirect to Reddit OAuth."""
    url = reddit_service.get_auth_url(state="reddit_connect")
    return RedirectResponse(url=url)


@router.get("/reddit/callback")
async def reddit_callback(
    code: str = Query(...),
    state: str = Query(None),
    db: AsyncSession = Depends(get_db)
):
    """Handle Reddit OAuth callback."""
    try:
        tokens = await reddit_service.exchange_code(code)
        user_info = await reddit_service.get_user_info(tokens["access_token"])
        await reddit_service.save_account(db, tokens, user_info)
        
        # Redirect to frontend with success
        return RedirectResponse(url="http://localhost:5173/?reddit=connected")
    except Exception as e:
        return RedirectResponse(url=f"http://localhost:5173/?reddit=error&message={str(e)}")
