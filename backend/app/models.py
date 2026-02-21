from sqlalchemy import Column, Integer, String, Text, DateTime, Boolean, Enum as SQLEnum
from sqlalchemy.sql import func
from datetime import datetime
import enum
from .database import Base


class Platform(str, enum.Enum):
    YOUTUBE = "youtube"
    REDDIT = "reddit"


class ContentType(str, enum.Enum):
    VIDEO = "video"
    YOUTUBE_COMMENT = "youtube_comment"
    POST = "post"
    REDDIT_COMMENT = "reddit_comment"


class Content(Base):
    __tablename__ = "content"
    
    id = Column(Integer, primary_key=True, index=True)
    platform = Column(SQLEnum(Platform), nullable=False)
    content_type = Column(SQLEnum(ContentType), nullable=False)
    
    # External IDs
    external_id = Column(String(255), nullable=False, unique=True)
    parent_id = Column(String(255), nullable=True)  # For comments: video_id or post_id
    
    # Content data
    title = Column(String(500), nullable=True)  # For videos/posts
    body = Column(Text, nullable=True)  # For comments or post body
    author = Column(String(255), nullable=True)
    author_url = Column(String(500), nullable=True)
    url = Column(String(500), nullable=False)
    thumbnail_url = Column(String(500), nullable=True)
    
    # Metadata
    score = Column(Integer, default=0)  # Upvotes/likes
    reply_count = Column(Integer, default=0)
    view_count = Column(Integer, default=0)
    
    # Relevance
    relevance_score = Column(Integer, default=0)  # 0-100
    relevance_reason = Column(Text, nullable=True)
    
    # Timestamps
    published_at = Column(DateTime, nullable=True)
    crawled_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())


class UserAccount(Base):
    __tablename__ = "user_accounts"
    
    id = Column(Integer, primary_key=True, index=True)
    platform = Column(SQLEnum(Platform), nullable=False)
    
    # OAuth tokens
    access_token = Column(Text, nullable=False)
    refresh_token = Column(Text, nullable=True)
    token_expires_at = Column(DateTime, nullable=True)
    
    # User info
    external_user_id = Column(String(255), nullable=True)
    username = Column(String(255), nullable=True)
    
    # Timestamps
    connected_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())


class CrawlJob(Base):
    __tablename__ = "crawl_jobs"
    
    id = Column(Integer, primary_key=True, index=True)
    platform = Column(SQLEnum(Platform), nullable=False)
    query = Column(String(500), nullable=False)
    status = Column(String(50), default="pending")  # pending, running, completed, failed
    items_found = Column(Integer, default=0)
    error_message = Column(Text, nullable=True)
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=func.now())
