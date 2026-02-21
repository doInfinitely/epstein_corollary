from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete
from typing import List, Optional
from pydantic import BaseModel
from ..database import get_db
from ..models import UserAccount, Platform

router = APIRouter(prefix="/accounts", tags=["accounts"])


class AccountResponse(BaseModel):
    platform: str
    username: Optional[str]
    connected: bool
    connected_at: Optional[str]
    
    class Config:
        from_attributes = True


@router.get("/", response_model=List[AccountResponse])
async def get_accounts(db: AsyncSession = Depends(get_db)):
    """Get all connected accounts."""
    result = await db.execute(select(UserAccount))
    accounts = result.scalars().all()
    
    # Build response with both platforms
    response = []
    
    for platform in Platform:
        account = next((a for a in accounts if a.platform == platform), None)
        response.append(AccountResponse(
            platform=platform.value,
            username=account.username if account else None,
            connected=account is not None,
            connected_at=account.connected_at.isoformat() if account and account.connected_at else None
        ))
    
    return response


@router.delete("/{platform}")
async def disconnect_account(platform: str, db: AsyncSession = Depends(get_db)):
    """Disconnect an account."""
    try:
        platform_enum = Platform(platform)
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Invalid platform: {platform}")
    
    await db.execute(
        delete(UserAccount).where(UserAccount.platform == platform_enum)
    )
    await db.commit()
    
    return {"status": "disconnected", "platform": platform}
