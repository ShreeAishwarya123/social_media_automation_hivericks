#!/usr/bin/env python3
"""
Background Scheduler for Social Media Automation
Handles scheduled posts and automated publishing
"""

import os
import sys
import logging
import asyncio
from datetime import datetime, timedelta
from typing import Dict, List, Any

# Add current directory to path for imports
sys.path.insert(0, os.path.dirname(__file__))

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.date import DateTrigger
from apscheduler.jobstores.memory import MemoryJobStore

from sqlalchemy.orm import Session
from app.database import get_db
from app.models import Post, PostPlatform, SocialMediaCredential

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class SocialMediaScheduler:
    """Background scheduler for processing scheduled social media posts"""

    def __init__(self):
        self.scheduler = AsyncIOScheduler(
            jobstores={'default': MemoryJobStore()},
            job_defaults={
                'coalesce': True,
                'max_instances': 1,
                'misfire_grace_time': 30
            },
            timezone='UTC'
        )

    def start(self):
        """Start the scheduler"""
        if not self.scheduler.running:
            self.scheduler.start()
            logger.info("Social Media Scheduler started")

            # Schedule the periodic check
            self.scheduler.add_job(
                self._process_due_posts,
                'interval',
                seconds=60,
                id='process_due_posts',
                name='Process Due Posts',
                replace_existing=True
            )

    def stop(self):
        """Stop the scheduler"""
        if self.scheduler.running:
            self.scheduler.shutdown()
            logger.info("Social Media Scheduler stopped")

    def schedule_post(self, post_id: int, scheduled_time: datetime):
        """Schedule a post for publishing at a specific time"""
        try:
            self.scheduler.add_job(
                self._publish_scheduled_post,
                trigger=DateTrigger(run_date=scheduled_time),
                args=[post_id],
                id=f'post_{post_id}',
                name=f'Publish Post {post_id}',
                replace_existing=True
            )
            logger.info(f"Scheduled post {post_id} for {scheduled_time}")
        except Exception as e:
            logger.error(f"Failed to schedule post {post_id}: {e}")

    async def _process_due_posts(self):
        """Check for posts that are due to be published"""
        try:
            db = next(get_db())
            due_time = datetime.utcnow() - timedelta(minutes=5)
            due_posts = db.query(Post).filter(
                Post.status == "scheduled",
                Post.scheduled_at <= datetime.utcnow(),
                Post.scheduled_at >= due_time
            ).all()

            for post in due_posts:
                logger.info(f"Processing due post: {post.id}")
                await self._publish_scheduled_post(post.id)

            db.close()
        except Exception as e:
            logger.error(f"Error processing due posts: {e}")

    async def _publish_scheduled_post(self, post_id: int):
        """Publish a scheduled post"""
        db = None
        try:
            db = next(get_db())
            post = db.query(Post).filter(Post.id == post_id).first()
            if not post or post.status != "scheduled":
                return

            logger.info(f"Publishing scheduled post {post_id}")
            
            # Import the post service here to avoid circular imports
            from app.services.post_service import publish_to_platforms, get_user_credentials_for_platforms
            
            platform_entries = db.query(PostPlatform).filter(PostPlatform.post_id == post_id).all()
            platforms = [p.platform for p in platform_entries]
            
            # Publish the post
            results = await publish_to_platforms(post, platforms, post.user_id, db)
            
            successful_posts = [r for r in results if r.get("status") == "posted"]
            post.status = "posted" if len(successful_posts) == len(platforms) else "partially_posted"
            if not successful_posts: 
                post.status = "failed"
            
            post.posted_at = datetime.utcnow()
            db.commit()

        except Exception as e:
            logger.error(f"Error publishing scheduled post {post_id}: {e}")
            if db:
                post = db.query(Post).filter(Post.id == post_id).first()
                if post: 
                    post.status = "failed"
                    db.commit()
        finally:
            if db: 
                db.close()

# --- GLOBAL INSTANCE AND EXPORTED FUNCTIONS ---

scheduler = SocialMediaScheduler()

def get_scheduler() -> SocialMediaScheduler:
    """Returns the global scheduler instance used by routers"""
    return scheduler

def start_scheduler():
    """Entry point to start the background process"""
    scheduler.start()

def stop_scheduler():
    """Graceful shutdown"""
    scheduler.stop()
