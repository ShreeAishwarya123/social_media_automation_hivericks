# app/services/post_service.py
import os
from sqlalchemy.orm import Session
from typing import List, Dict
from ..models import SocialMediaCredential, Post, PostPlatform, User
from datetime import datetime

# Import platform automations
from platforms.instagram import InstagramAutomation
from platforms.facebook import FacebookAutomation
from platforms.linkedin import LinkedInAutomation
from platforms.youtube import YouTubeAutomation

def get_user_credentials_for_platforms(user_id: int, platforms: List[str], db: Session) -> dict:
    """Get user credentials for specified platforms"""
    credentials = {}
    for platform in platforms:
        cred = db.query(SocialMediaCredential).filter(
            SocialMediaCredential.user_id == user_id,
            SocialMediaCredential.platform == platform,
            SocialMediaCredential.is_active == True
        ).first()

        if cred:
            credentials[platform] = cred
    return credentials

async def publish_to_platforms(
    post: Post,
    platforms_list: List[str],
    user_id: int,
    db: Session
) -> List[Dict]:
    """Publishes a given post to the specified platforms."""
    credentials = get_user_credentials_for_platforms(user_id, platforms_list, db)
    results = []

    for platform in platforms_list:
        if platform not in credentials:
            results.append({
                "platform": platform,
                "status": "failed",
                "error_message": "No credentials configured for this platform"
            })
            continue

        try:
            cred = credentials[platform]
            print(f"DEBUG: Publishing to {platform} with content_type={post.content_type}, media_url={post.media_url}")

            if platform == "instagram":
                instagram = InstagramAutomation(
                    cred.credential_data.get("username"),
                    cred.credential_data.get("password")
                )
                if not instagram.login():
                    raise Exception("Instagram login failed")

                if post.content_type == "image" and post.media_url and os.path.exists(post.media_url):
                    result_api = instagram.post_photo(post.media_url, post.content)
                elif post.content_type == "video" and post.media_url and os.path.exists(post.media_url):
                    result_api = instagram.post_reels(post.media_url, post.content)
                else:
                    raise Exception(f"Unsupported content type for Instagram: {post.content_type}")

                if result_api and result_api.get("success"):
                    result = {
                        "platform": platform,
                        "status": "posted",
                        "post_url": f"https://instagram.com/p/{result_api.get('code', post.id)}",
                        "post_id": result_api.get("media_id", f"{platform}_{post.id}")
                    }
                else:
                    raise Exception(result_api.get("error", "Unknown Instagram posting error") if result_api else "Posting failed")

            elif platform == "facebook":
                facebook = FacebookAutomation(
                    cred.credential_data.get("access_token"),
                    cred.credential_data.get("page_id")
                )
                if post.content_type == "text":
                    result_api = facebook.post_text(post.content)
                elif post.content_type == "image" and post.media_url and os.path.exists(post.media_url):
                    result_api = facebook.post_photo(post.media_url, post.content)
                elif post.content_type == "video" and post.media_url and os.path.exists(post.media_url):
                    result_api = facebook.post_video(post.media_url, post.content)
                else:
                    raise Exception(f"Unsupported content type for Facebook: {post.content_type}")

                if result_api and result_api.get("success"):
                    result = {
                        "platform": platform,
                        "status": "posted",
                        "post_url": f"https://facebook.com/{result_api.get('post_id', post.id)}",
                        "post_id": result_api.get("post_id", f"{platform}_{post.id}")
                    }
                else:
                    raise Exception("Facebook posting failed")

            elif platform == "linkedin":
                linkedin = LinkedInAutomation(
                    cred.credential_data.get("access_token"),
                    cred.credential_data.get("person_urn")
                )
                if post.content_type == "text":
                    result_api = linkedin.post_text(post.content)
                elif post.content_type == "image" and post.media_url and os.path.exists(post.media_url):
                    result_api = linkedin.post_with_image(post.content, post.media_url)
                elif post.content_type == "video" and post.media_url and os.path.exists(post.media_url):
                    result_api = linkedin.post_with_video(post.content, post.media_url)
                else:
                    raise Exception(f"Unsupported content type for LinkedIn: {post.content_type}")

                if result_api and result_api.get("success"):
                    result = {
                        "platform": platform,
                        "status": "posted",
                        "post_url": f"https://linkedin.com/feed/update/{result_api.get('post_id', post.id)}",
                        "post_id": result_api.get("post_id", f"{platform}_{post.id}")
                    }
                else:
                    raise Exception("LinkedIn posting failed")

            elif platform == "youtube":
                youtube = YouTubeAutomation(
                    cred.credential_data.get("client_secrets_file"),
                    cred.credential_data.get("credentials_file")
                )
                if not youtube.authenticate():
                    raise Exception("YouTube authentication failed")
                
                if post.content_type == "video" and post.media_url and os.path.exists(post.media_url):
                    # Extract title from content or use default
                    title = post.content.split('\n')[0] if post.content else f"Video {post.id}"
                    description = post.content
                    result_api = youtube.upload_video(post.media_url, title, description, privacy_status="public")
                else:
                    raise Exception(f"YouTube only supports video content, got: {post.content_type}")

                if result_api and result_api.get("success"):
                    result = {
                        "platform": platform,
                        "status": "posted",
                        "post_url": result_api.get("url", f"https://youtube.com/watch?v={result_api.get('video_id', post.id)}"),
                        "post_id": result_api.get("video_id", f"{platform}_{post.id}")
                    }
                else:
                    raise Exception(result_api.get("error", "YouTube posting failed") if result_api else "YouTube posting failed")

            else:
                raise Exception(f"Platform {platform} not implemented yet")

            # Update platform status
            platform_entry = db.query(PostPlatform).filter(
                PostPlatform.post_id == post.id,
                PostPlatform.platform == platform
            ).first()

            if platform_entry:
                platform_entry.status = "posted"
                platform_entry.post_url = result["post_url"]
                platform_entry.platform_post_id = result["post_id"]
                platform_entry.posted_at = datetime.utcnow()

            results.append(result)

        except Exception as e:
            error_msg = str(e)
            results.append({
                "platform": platform,
                "status": "failed",
                "error_message": error_msg
            })

    # Update post status
    successful_posts = [r for r in results if r["status"] == "posted"]
    if len(successful_posts) == len(platforms_list):
        post.status = "posted"
    elif len(successful_posts) > 0:
        post.status = "partially_posted"
    else:
        post.status = "failed"

    db.commit()
    db.refresh(post) # Refresh post object to reflect new status

    return results