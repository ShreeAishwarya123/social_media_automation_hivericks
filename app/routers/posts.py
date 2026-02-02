"""
Posts router - manage social media posts and publishing
"""

print("DEBUG: Loading posts router...")

from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime
import os
import shutil
import json
import time # For unique filenames, using timestamp if uuid is not preferred
import uuid # For unique filenames

from dotenv import load_dotenv
load_dotenv()

from ..database import get_db
from ..models import User, Post, PostPlatform, SocialMediaCredential
from ..auth import get_current_user
from ..config import settings

# Import scheduler (if still used for scheduled posts, even if not Gemini-generated)
# from scripts.scheduler import get_scheduler  # Disabled since scheduler.py was deleted

# Import the new post_service
from ..services.post_service import publish_to_platforms, get_user_credentials_for_platforms

router = APIRouter()

# Pydantic models
class PostCreate(BaseModel):
    title: Optional[str] = None
    content: str
    content_type: str  # text, image, video
    platforms: List[str]  # List of platform names
    scheduled_at: Optional[datetime] = None
    # Removed use_gemini and gemini_prompt as they are not part of the new flow

class PostUpdate(BaseModel):
    title: Optional[str] = None
    content: Optional[str] = None
    platforms: Optional[List[str]] = None
    scheduled_at: Optional[datetime] = None

class PostResponse(BaseModel):
    id: int
    title: Optional[str]
    content: str
    content_type: str
    media_url: Optional[str]
    media_type: Optional[str]
    status: str
    platforms: List[str]
    scheduled_at: Optional[datetime]
    created_at: datetime

    class Config:
        from_attributes = True

class PlatformStatus(BaseModel):
    platform: str
    status: str
    post_url: Optional[str]
    error_message: Optional[str]

# NOTE: get_user_credentials_for_platforms is now in app/services/post_service.py

@router.post("", response_model=PostResponse)
async def create_post(
    title: Optional[str] = Form(None),
    content: str = Form(...),
    content_type: str = Form(...),
    platforms: str = Form(...),  # JSON string of platform list
    scheduled_at: Optional[str] = Form(None),
    media_file: Optional[UploadFile] = File(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Create a new post by uploading content or providing text"""

    platforms_list = json.loads(platforms)

    media_url = None
    media_filename = None
    media_type = None

    if media_file:
        # Validate file size
        # Ensure settings.max_upload_size is defined in app/config.py
        if media_file.file.seek(0, 2) > settings.max_upload_size:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail=f"File too large. Maximum size: {settings.max_upload_size} bytes"
            )
        media_file.file.seek(0)

        # Ensure settings.upload_dir is defined and points to /app/uploads
        os.makedirs(settings.upload_dir, exist_ok=True)

        # Save file
        file_extension = os.path.splitext(media_file.filename)[1]
        unique_filename = f"{current_user.id}_{uuid.uuid4()}{file_extension}" # Using uuid for more robust uniqueness
        file_path = os.path.join(settings.upload_dir, unique_filename)

        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(media_file.file, buffer)

        media_url = file_path
        media_filename = media_file.filename
        media_type = media_file.content_type # Store content type from upload

    scheduled_datetime = None
    if scheduled_at and scheduled_at.strip() and scheduled_at.lower() != 'null':
        try:
            scheduled_datetime = datetime.fromisoformat(scheduled_at.replace("Z", "+00:00"))
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid scheduled_at format"
            )

    db_post = Post(
        user_id=current_user.id,
        title=title,
        content=content,
        content_type=content_type,
        media_url=media_url,
        media_filename=media_filename,
        media_type=media_type, # Store media type
        scheduled_at=scheduled_datetime,
        is_scheduled=scheduled_datetime is not None
    )

    db.add(db_post)
    db.commit()
    db.refresh(db_post)

    for platform in platforms_list:
        db_platform = PostPlatform(
            post_id=db_post.id,
            platform=platform
        )
        db.add(db_platform)

    db.commit()

    # Check if this should be posted immediately
    current_time = datetime.utcnow()
    should_post_immediately = scheduled_datetime is None or scheduled_datetime <= current_time

    if should_post_immediately:
        await publish_to_platforms(db_post, platforms_list, current_user.id, db)
        # Refresh the post object to get the updated status after publishing
        db.refresh(db_post)
        # If posting was successful and it was a media upload, clean up the local file
        if db_post.status in ["posted", "partially_posted"] and db_post.media_url and os.path.exists(db_post.media_url):
            try:
                os.remove(db_post.media_url)
                print(f"DEBUG: Cleaned up uploaded file: {db_post.media_url}")
            except Exception as e:
                print(f"WARNING: Failed to delete uploaded file {db_post.media_url}: {e}")
    else:
        scheduler = get_scheduler()
        scheduler.schedule_post(db_post.id, scheduled_datetime)


    return PostResponse(
        id=db_post.id,
        title=db_post.title,
        content=db_post.content,
        content_type=db_post.content_type,
        media_url=db_post.media_url,
        media_type=db_post.media_type,
        status=db_post.status,
        platforms=platforms_list,
        scheduled_at=db_post.scheduled_at,
        created_at=db_post.created_at
    )

@router.get("", response_model=List[PostResponse])
async def get_posts(
    skip: int = 0,
    limit: int = 10,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get user\"s posts"""
    posts = db.query(Post).filter(Post.user_id == current_user.id).offset(skip).limit(limit).all()

    result = []
    for post in posts:
        platforms = [p.platform for p in post.platforms]
        result.append(PostResponse(
            id=post.id,
            title=post.title,
            content=post.content,
            content_type=post.content_type,
            media_url=post.media_url,
            media_type=post.media_type,
            status=post.status,
            platforms=platforms,
            scheduled_at=post.scheduled_at,
            created_at=post.created_at
        ))

    return result

@router.post("/{post_id}/publish")
async def publish_post(
    post_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Publish a post to all specified platforms"""

    post = db.query(Post).filter(
        Post.id == post_id,
        Post.user_id == current_user.id
    ).first()

    if not post:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Post not found"
        )

    platforms_list = [p.platform for p in post.platforms]

    results = await publish_to_platforms(post, platforms_list, current_user.id, db)
    
    return {"results": results}


@router.delete("/{post_id}")
async def delete_post(
    post_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Delete a post"""
    post = db.query(Post).filter(
        Post.id == post_id,
        Post.user_id == current_user.id
    ).first()

    if not post:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Post not found"
        )

    if post.media_url and os.path.exists(post.media_url):
        os.remove(post.media_url)

    db.delete(post)
    db.commit()

    return {"message": "Post deleted successfully"}
