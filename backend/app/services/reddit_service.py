import httpx
import base64
from datetime import datetime, timedelta
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from ..models import UserAccount, Platform
from ..config import settings


class RedditService:
    """Service for Reddit OAuth and API interactions."""
    
    OAUTH_URL = "https://www.reddit.com/api/v1/authorize"
    TOKEN_URL = "https://www.reddit.com/api/v1/access_token"
    API_BASE = "https://oauth.reddit.com"
    SCOPES = ["identity", "submit", "read"]
    
    def get_auth_url(self, state: str = "") -> str:
        """Generate OAuth authorization URL."""
        params = {
            "client_id": settings.REDDIT_CLIENT_ID,
            "response_type": "code",
            "state": state,
            "redirect_uri": settings.REDDIT_REDIRECT_URI,
            "duration": "permanent",
            "scope": " ".join(self.SCOPES)
        }
        query = "&".join(f"{k}={v}" for k, v in params.items())
        return f"{self.OAUTH_URL}?{query}"
    
    def _get_auth_header(self) -> str:
        """Get Basic auth header for token requests."""
        credentials = f"{settings.REDDIT_CLIENT_ID}:{settings.REDDIT_CLIENT_SECRET}"
        encoded = base64.b64encode(credentials.encode()).decode()
        return f"Basic {encoded}"
    
    async def exchange_code(self, code: str) -> dict:
        """Exchange authorization code for tokens."""
        async with httpx.AsyncClient() as client:
            response = await client.post(
                self.TOKEN_URL,
                headers={
                    "Authorization": self._get_auth_header(),
                    "User-Agent": settings.REDDIT_USER_AGENT
                },
                data={
                    "grant_type": "authorization_code",
                    "code": code,
                    "redirect_uri": settings.REDDIT_REDIRECT_URI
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
                headers={
                    "Authorization": self._get_auth_header(),
                    "User-Agent": settings.REDDIT_USER_AGENT
                },
                data={
                    "grant_type": "refresh_token",
                    "refresh_token": refresh_token
                }
            )
            
            if response.status_code != 200:
                raise Exception(f"Token refresh failed: {response.text}")
            
            return response.json()
    
    async def get_user_info(self, access_token: str) -> dict:
        """Get Reddit user info."""
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{self.API_BASE}/api/v1/me",
                headers={
                    "Authorization": f"Bearer {access_token}",
                    "User-Agent": settings.REDDIT_USER_AGENT
                }
            )
            
            if response.status_code != 200:
                raise Exception(f"Failed to get user info: {response.text}")
            
            data = response.json()
            return {
                "id": data.get("id", ""),
                "name": data.get("name", "Unknown")
            }
    
    async def save_account(self, db: AsyncSession, tokens: dict, user_info: dict):
        """Save or update Reddit account."""
        result = await db.execute(
            select(UserAccount).where(UserAccount.platform == Platform.REDDIT)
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
            account.username = user_info.get("name", "")
        else:
            account = UserAccount(
                platform=Platform.REDDIT,
                access_token=tokens["access_token"],
                refresh_token=tokens.get("refresh_token"),
                token_expires_at=expires_at,
                external_user_id=user_info.get("id", ""),
                username=user_info.get("name", "")
            )
            db.add(account)
        
        await db.commit()
        return account
    
    async def get_valid_token(self, db: AsyncSession) -> str | None:
        """Get a valid access token, refreshing if necessary."""
        result = await db.execute(
            select(UserAccount).where(UserAccount.platform == Platform.REDDIT)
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
    
    async def post_comment(self, db: AsyncSession, parent_fullname: str, text: str) -> dict:
        """Post a comment on Reddit (to a post or as a reply to a comment).
        
        parent_fullname should be:
        - t3_<post_id> for commenting on a post
        - t1_<comment_id> for replying to a comment
        """
        token = await self.get_valid_token(db)
        if not token:
            raise Exception("Reddit account not connected")
        
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.API_BASE}/api/comment",
                headers={
                    "Authorization": f"Bearer {token}",
                    "User-Agent": settings.REDDIT_USER_AGENT
                },
                data={
                    "thing_id": parent_fullname,
                    "text": text,
                    "api_type": "json"
                }
            )
            
            if response.status_code != 200:
                raise Exception(f"Failed to post comment: {response.text}")
            
            data = response.json()
            
            # Check for errors in response
            errors = data.get("json", {}).get("errors", [])
            if errors:
                raise Exception(f"Reddit API error: {errors}")
            
            return data


reddit_service = RedditService()
