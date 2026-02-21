import httpx
from datetime import datetime, timedelta
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from ..models import UserAccount, Platform
from ..config import settings


class YouTubeService:
    """Service for YouTube OAuth and API interactions."""
    
    OAUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
    TOKEN_URL = "https://oauth2.googleapis.com/token"
    SCOPES = [
        "https://www.googleapis.com/auth/youtube.force-ssl",
        "https://www.googleapis.com/auth/userinfo.profile"
    ]
    
    def get_auth_url(self, state: str = "") -> str:
        """Generate OAuth authorization URL."""
        params = {
            "client_id": settings.YOUTUBE_CLIENT_ID,
            "redirect_uri": settings.YOUTUBE_REDIRECT_URI,
            "response_type": "code",
            "scope": " ".join(self.SCOPES),
            "access_type": "offline",
            "prompt": "consent",
            "state": state
        }
        query = "&".join(f"{k}={v}" for k, v in params.items())
        return f"{self.OAUTH_URL}?{query}"
    
    async def exchange_code(self, code: str) -> dict:
        """Exchange authorization code for tokens."""
        async with httpx.AsyncClient() as client:
            response = await client.post(
                self.TOKEN_URL,
                data={
                    "client_id": settings.YOUTUBE_CLIENT_ID,
                    "client_secret": settings.YOUTUBE_CLIENT_SECRET,
                    "code": code,
                    "grant_type": "authorization_code",
                    "redirect_uri": settings.YOUTUBE_REDIRECT_URI
                }
            )
            
            if response.status_code != 200:
                raise Exception(f"Token exchange failed: {response.text}")
            
            return response.json()
    
    async def refresh_token(self, refresh_token: str) -> dict:
        """Refresh an expired access token."""
        async with httpx.AsyncClient() as client:
            response = await client.post(
                self.TOKEN_URL,
                data={
                    "client_id": settings.YOUTUBE_CLIENT_ID,
                    "client_secret": settings.YOUTUBE_CLIENT_SECRET,
                    "refresh_token": refresh_token,
                    "grant_type": "refresh_token"
                }
            )
            
            if response.status_code != 200:
                raise Exception(f"Token refresh failed: {response.text}")
            
            return response.json()
    
    async def get_user_info(self, access_token: str) -> dict:
        """Get YouTube channel info for the authenticated user."""
        async with httpx.AsyncClient() as client:
            response = await client.get(
                "https://www.googleapis.com/youtube/v3/channels",
                params={"part": "snippet", "mine": "true"},
                headers={"Authorization": f"Bearer {access_token}"}
            )
            
            if response.status_code != 200:
                raise Exception(f"Failed to get user info: {response.text}")
            
            data = response.json()
            items = data.get("items", [])
            
            if not items:
                return {"id": "", "title": "Unknown"}
            
            channel = items[0]
            return {
                "id": channel.get("id", ""),
                "title": channel.get("snippet", {}).get("title", "Unknown")
            }
    
    async def save_account(self, db: AsyncSession, tokens: dict, user_info: dict):
        """Save or update YouTube account."""
        # Check for existing account
        result = await db.execute(
            select(UserAccount).where(UserAccount.platform == Platform.YOUTUBE)
        )
        account = result.scalar_one_or_none()
        
        expires_at = None
        if "expires_in" in tokens:
            expires_at = datetime.utcnow() + timedelta(seconds=tokens["expires_in"])
        
        if account:
            account.access_token = tokens["access_token"]
            if "refresh_token" in tokens:
                account.refresh_token = tokens["refresh_token"]
            account.token_expires_at = expires_at
            account.external_user_id = user_info.get("id", "")
            account.username = user_info.get("title", "")
        else:
            account = UserAccount(
                platform=Platform.YOUTUBE,
                access_token=tokens["access_token"],
                refresh_token=tokens.get("refresh_token"),
                token_expires_at=expires_at,
                external_user_id=user_info.get("id", ""),
                username=user_info.get("title", "")
            )
            db.add(account)
        
        await db.commit()
        return account
    
    async def get_valid_token(self, db: AsyncSession) -> str | None:
        """Get a valid access token, refreshing if necessary."""
        result = await db.execute(
            select(UserAccount).where(UserAccount.platform == Platform.YOUTUBE)
        )
        account = result.scalar_one_or_none()
        
        if not account:
            return None
        
        # Check if token needs refresh
        if account.token_expires_at and account.token_expires_at < datetime.utcnow():
            if account.refresh_token:
                tokens = await self.refresh_token(account.refresh_token)
                account.access_token = tokens["access_token"]
                if "expires_in" in tokens:
                    account.token_expires_at = datetime.utcnow() + timedelta(seconds=tokens["expires_in"])
                await db.commit()
        
        return account.access_token
    
    async def post_comment(self, db: AsyncSession, video_id: str, text: str) -> dict:
        """Post a comment on a YouTube video."""
        token = await self.get_valid_token(db)
        if not token:
            raise Exception("YouTube account not connected")
        
        async with httpx.AsyncClient() as client:
            response = await client.post(
                "https://www.googleapis.com/youtube/v3/commentThreads",
                params={"part": "snippet"},
                headers={
                    "Authorization": f"Bearer {token}",
                    "Content-Type": "application/json"
                },
                json={
                    "snippet": {
                        "videoId": video_id,
                        "topLevelComment": {
                            "snippet": {
                                "textOriginal": text
                            }
                        }
                    }
                }
            )
            
            if response.status_code not in [200, 201]:
                raise Exception(f"Failed to post comment: {response.text}")
            
            return response.json()
    
    async def reply_to_comment(self, db: AsyncSession, parent_id: str, text: str) -> dict:
        """Reply to an existing YouTube comment."""
        token = await self.get_valid_token(db)
        if not token:
            raise Exception("YouTube account not connected")
        
        async with httpx.AsyncClient() as client:
            response = await client.post(
                "https://www.googleapis.com/youtube/v3/comments",
                params={"part": "snippet"},
                headers={
                    "Authorization": f"Bearer {token}",
                    "Content-Type": "application/json"
                },
                json={
                    "snippet": {
                        "parentId": parent_id,
                        "textOriginal": text
                    }
                }
            )
            
            if response.status_code not in [200, 201]:
                raise Exception(f"Failed to reply: {response.text}")
            
            return response.json()


youtube_service = YouTubeService()
