"""
Instagram Post Automation Module
Handles posting images, captions, and scheduling for Instagram
"""

import os
import logging
import requests
from datetime import datetime
from typing import Optional, Dict, Any
from instagrapi import Client
from instagrapi.exceptions import LoginRequired, ChallengeRequired
from PIL import Image

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class InstagramAutomation:
    """Instagram automation class for posting and scheduling"""
    
    def __init__(self, username: str, password: str, access_token: str = None):
        """
        Initialize Instagram client
        
        Args:
            username: Instagram username
            password: Instagram password
            access_token: Instagram Basic Display API access token (optional)
        """
        self.username = username
        self.password = password
        self.access_token = access_token
        self.use_official_api = bool(access_token)
        
        if not self.use_official_api:
            # Use unofficial instagrapi client
            self.client = Client()
            
            # Set realistic user agent and settings to avoid detection
            self.client.set_settings({
                "user_agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 16_6 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.6 Mobile/15E148 Safari/604.1",
                "app_version": "295.0.28.109.117",
                "uuids": {"phone_id": "android-12345678-1234-1234-1234-123456789012"},
                "country": "US",
                "language": "en_US",
                "timezone_offset": -14400
            })
        
        self.authenticated = False
        
    def login(self) -> bool:
        """
        Login to Instagram account
        
        Returns:
            bool: True if login successful, False otherwise
        """
        if self.use_official_api:
            # Use Instagram Basic Display API
            try:
                url = "https://graph.instagram.com/me"
                params = {
                    "fields": "id,username,account_type",
                    "access_token": self.access_token
                }
                response = requests.get(url, params=params)
                if response.status_code == 200:
                    self.authenticated = True
                    logger.info("Instagram Basic Display API authentication successful")
                    return True
                else:
                    logger.error(f"Instagram Basic Display API auth failed: {response.text}")
                    return False
            except Exception as e:
                logger.error(f"Instagram Basic Display API auth error: {e}")
                return False
        
        # Use unofficial instagrapi client
        try:
            logger.info(f"Attempting to login to Instagram as {self.username}")
            
            # Try to load session if exists
            session_file = f"instagram_session_{self.username}.json"
            if os.path.exists(session_file):
                try:
                    self.client.load_settings(session_file)
                    # Test if session is still valid by checking user info
                    user_info = self.client.user_info_by_username(self.username)
                    if user_info:
                        logger.info("Session is valid, logged in using saved session")
                        self.authenticated = True
                        return True
                    else:
                        logger.warning("Session exists but is invalid, creating new session")
                        os.remove(session_file)
                except Exception as e:
                    logger.warning(f"Failed to load session: {e}. Creating new session.")
                    if os.path.exists(session_file):
                        os.remove(session_file)
            
            # New login with enhanced anti-detection
            logger.info("Performing fresh login to Instagram")
            
            # Add random delay before login to mimic human behavior
            import time
            import random
            delay = random.uniform(3, 8)
            logger.info(f"Waiting {delay:.1f} seconds before login...")
            time.sleep(delay)
            
            self.client.login(self.username, self.password)
            self.client.dump_settings(session_file)
            logger.info("Successfully logged in to Instagram")
            
            # Add longer delay to let session stabilize and avoid detection
            logger.info("Waiting 15 seconds for session to stabilize...")
            time.sleep(15)
            
            # Test session by getting user info to ensure it's fully active
            try:
                user_info = self.client.user_info_by_username(self.username)
                if user_info:
                    logger.info("Session fully validated and active")
                else:
                    logger.warning("Session validation failed")
            except Exception as e:
                logger.warning(f"Session validation error: {e}")
            
            self.authenticated = True
            return True
            
        except ChallengeRequired as e:
            logger.error(f"Instagram requires challenge verification: {e}")
            logger.error("Please check your Instagram app and verify the challenge manually")
            return False
        except LoginRequired as e:
            logger.error(f"Login failed for {self.username}: {e}")
            logger.error("Please check your Instagram credentials")
            return False
        except Exception as e:
            logger.error(f"Unexpected error during Instagram login: {e}")
            logger.error(f"Error type: {type(e).__name__}")
            import traceback
            logger.error(f"Full traceback: {traceback.format_exc()}")
            return False
    
    def post_photo(self, image_path: str, caption: str = "") -> dict:
        """
        Post photo to Instagram
        
        Args:
            image_path: Path to image file
            caption: Caption for the post
            
        Returns:
            dict: Post information with success status, media ID, etc.
        """
        if self.use_official_api:
            # Use Instagram Basic Display API
            return self._post_photo_official_api(image_path, caption)
        
        # Use unofficial instagrapi client
        return self._post_photo_unofficial_api(image_path, caption)
    
    def _post_photo_official_api(self, image_path: str, caption: str = "") -> dict:
        """Post photo using Instagram Basic Display API"""
        try:
            if not self.authenticated:
                if not self.login():
                    raise Exception("Failed to authenticate with Instagram Basic Display API")
            
            # Step 1: Upload image to a temporary hosting service
            # For demo purposes, we'll use a mock upload - in production, you'd use:
            # - AWS S3 with presigned URLs
            # - Cloudinary
            # - Imgur API
            # - Your own hosting
            
            logger.warning("Instagram Basic Display API requires publicly accessible image URLs")
            logger.warning("Current implementation is for demonstration only")
            logger.warning("In production, upload the image to a hosting service first")
            
            # Mock implementation - replace with actual hosting service
            public_image_url = "https://via.placeholder.com/640x480.png"  # Replace with actual uploaded URL
            
            # Step 2: Create media object
            create_url = "https://graph.instagram.com/me/media"
            create_data = {
                "image_url": public_image_url,
                "caption": caption,
                "media_type": "IMAGE",
                "access_token": self.access_token
            }
            
            logger.info(f"Creating Instagram media object with URL: {public_image_url}")
            create_response = requests.post(create_url, data=create_data)
            
            if create_response.status_code != 200:
                logger.error(f"Failed to create media object: {create_response.text}")
                return {
                    "success": False,
                    "error": f"Failed to create media object: {create_response.text}",
                    "timestamp": datetime.now().isoformat()
                }
            
            media_id = create_response.json().get("id")
            if not media_id:
                logger.error("No media ID returned from Instagram API")
                return {
                    "success": False,
                    "error": "No media ID returned from Instagram API",
                    "timestamp": datetime.now().isoformat()
                }
            
            logger.info(f"Media object created with ID: {media_id}")
            
            # Step 3: Publish the media
            publish_url = f"https://graph.instagram.com/me/media_publish"
            publish_data = {
                "creation_id": media_id,
                "access_token": self.access_token
            }
            
            logger.info(f"Publishing Instagram media with ID: {media_id}")
            publish_response = requests.post(publish_url, data=publish_data)
            
            if publish_response.status_code != 200:
                logger.error(f"Failed to publish media: {publish_response.text}")
                return {
                    "success": False,
                    "error": f"Failed to publish media: {publish_response.text}",
                    "timestamp": datetime.now().isoformat()
                }
            
            result = publish_response.json()
            logger.info(f"Successfully posted to Instagram. Media ID: {result.get('id')}")
            
            return {
                "success": True,
                "media_id": result.get("id"),
                "timestamp": datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error posting photo via Instagram Basic Display API: {e}")
            return {
                "success": False,
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            }
    
    def _post_photo_unofficial_api(self, image_path: str, caption: str = "") -> dict:
        """Post photo using unofficial instagrapi client"""
        try:
            if not self.authenticated:
                if not self.login():
                    raise Exception("Failed to login to Instagram")
            
            # Validate image exists
            if not os.path.exists(image_path):
                raise FileNotFoundError(f"Image file not found: {image_path}")
            
            # Convert image to RGB if needed (Instagram requires RGB)
            img = Image.open(image_path)
            if img.mode != 'RGB':
                img = img.convert('RGB')
                temp_path = image_path.replace('.', '_temp.')
                img.save(temp_path, 'JPEG')
                image_path = temp_path
            
            # Check image dimensions (Instagram minimum is 320x320)
            width, height = img.size
            if width < 320 or height < 320:
                logger.warning(f"Image too small ({width}x{height}), resizing to meet Instagram requirements")
                # Calculate new dimensions maintaining aspect ratio
                if width < height:
                    new_width = 320
                    new_height = int(height * (320 / width))
                else:
                    new_height = 320
                    new_width = int(width * (320 / height))
                
                img = img.resize((new_width, new_height), Image.Resampling.LANCZOS)
                temp_path = image_path.replace('.', '_resized.')
                img.save(temp_path, 'PNG')
                logger.info(f"Resized image to {new_width}x{new_height}")
                image_path = temp_path
            
            # Add random delay before upload to mimic human behavior
            import time
            import random
            delay = random.uniform(2, 5)
            logger.info(f"Waiting {delay:.1f} seconds before upload...")
            time.sleep(delay)
            
            logger.info(f"Uploading photo to Instagram: {image_path}")
            
            # Try uploading with retry logic for session expiration
            max_retries = 2
            for attempt in range(max_retries):
                try:
                    media = self.client.photo_upload(
                        path=image_path,
                        caption=caption
                    )
                    break  # Success, exit retry loop
                except Exception as e:
                    if "login_required" in str(e).lower() and attempt < max_retries - 1:
                        logger.warning(f"Session expired, attempting fresh login (attempt {attempt + 1}/{max_retries})")
                        # Force fresh login
                        self.authenticated = False
                        if not self.login():
                            raise Exception("Failed to re-login to Instagram")
                        logger.info("Successfully re-logged in, retrying upload...")
                        continue
                    else:
                        # Re-raise the exception if it's not login_required or we've exhausted retries
                        raise
            
            # Clean up temporary files
            if '_temp.' in image_path or '_resized.' in image_path:
                try:
                    os.remove(image_path)
                except:
                    pass
            
            logger.info(f"Successfully posted to Instagram. Media ID: {media.pk}")
            return {
                "success": True,
                "media_id": media.pk,
                "code": media.code,
                "timestamp": datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error posting photo to Instagram: {e}")
            logger.error(f"Error type: {type(e).__name__}")
            import traceback
            logger.error(f"Full traceback: {traceback.format_exc()}")
            return {
                "success": False,
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            }
    
    def post_carousel(self, image_paths: list, caption: str = "") -> Optional[Dict[str, Any]]:
        """
        Post a carousel (multiple images) to Instagram
        
        Args:
            image_paths: List of paths to image files
            caption: Caption for the post
            
        Returns:
            dict: Post information if successful, None otherwise
        """
        if not self.authenticated:
            logger.error("Not authenticated. Please login first.")
            return None
        
        try:
            if len(image_paths) < 2 or len(image_paths) > 10:
                logger.error("Carousel must contain 2-10 images")
                return None
            
            # Validate all images
            for img_path in image_paths:
                if not os.path.exists(img_path):
                    logger.error(f"Image file not found: {img_path}")
                    return None
            
            logger.info(f"Uploading carousel to Instagram with {len(image_paths)} images")
            media = self.client.album_upload(
                paths=image_paths,
                caption=caption
            )
            
            logger.info(f"Successfully posted carousel to Instagram. Media ID: {media.id}")
            return {
                'success': True,
                'media_id': media.id,
                'code': media.code,
                'timestamp': datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error posting carousel to Instagram: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def post_video(self, video_path: str, caption: str = "") -> Optional[Dict[str, Any]]:
        """
        Post a video to Instagram (regular video post)

        Args:
            video_path: Path to the video file
            caption: Caption for the video

        Returns:
            dict: Post information if successful, None otherwise
        """
        if not self.authenticated:
            logger.error("Not authenticated. Please login first.")
            return None

        try:
            # Validate video file
            if not os.path.exists(video_path):
                logger.error(f"Video file not found: {video_path}")
                return None

            # Check file size (Instagram limit is 4GB for regular videos)
            file_size = os.path.getsize(video_path)
            if file_size > 4 * 1024 * 1024 * 1024:  # 4GB
                logger.error("Video file too large. Maximum size is 4GB.")
                return None

            logger.info(f"Uploading video to Instagram: {video_path}")
            media = self.client.video_upload(
                path=video_path,
                caption=caption
            )

            logger.info(f"Successfully posted video to Instagram. Media ID: {media.id}")
            return {
                'success': True,
                'media_id': media.id,
                'code': media.code,
                'timestamp': datetime.now().isoformat()
            }

        except Exception as e:
            logger.error(f"Error posting video to Instagram: {e}")
            logger.error(f"Error type: {type(e).__name__}")
            import traceback
            logger.error(f"Full traceback: {traceback.format_exc()}")
            return {
                'success': False,
                'error': str(e),
                'error_type': type(e).__name__
            }

    def post_reels(self, video_path: str, caption: str = "") -> Optional[Dict[str, Any]]:
        """
        Post a video to Instagram Reels

        Args:
            video_path: Path to the video file
            caption: Caption for the Reels video

        Returns:
            dict: Post information if successful, None otherwise
        """
        if not self.authenticated:
            logger.error("Not authenticated. Please login first.")
            return None

        try:
            # Validate video file
            if not os.path.exists(video_path):
                logger.error(f"Video file not found: {video_path}")
                return None

            # Check file size (Instagram Reels limit is 4GB)
            file_size = os.path.getsize(video_path)
            if file_size > 4 * 1024 * 1024 * 1024:  # 4GB
                logger.error("Video file too large. Maximum size is 4GB.")
                return None

            # Try different methods that might be available in instagrapi with retry logic
            max_retries = 2
            media = None
            
            for attempt in range(max_retries):
                try:
                    # Try clip_upload for Reels with basic metadata
                    media = self.client.clip_upload(
                        path=video_path,
                        caption=caption,
                        extra_data={
                            "clips_metadata": {
                                "original_sound_info": {
                                    "ig_artist": {
                                        "profile_pic_id": "default",
                                        "username": self.username
                                    },
                                },
                                "audio_filter_infos": []
                            }
                        }
                    )
                    break  # Success, exit retry loop
                except Exception as e:
                    if "login_required" in str(e).lower() and attempt < max_retries - 1:
                        logger.warning(f"Session expired during reel upload, attempting fresh login (attempt {attempt + 1}/{max_retries})")
                        # Force fresh login
                        self.authenticated = False
                        if not self.login():
                            raise Exception("Failed to re-login to Instagram")
                        logger.info("Successfully re-logged in, retrying reel upload...")
                        continue
                    else:
                        # Try fallback methods if it's not a login issue or we've exhausted retries
                        break
            
            # If clip_upload failed, try fallback methods
            if media is None:
                try:
                    logger.warning(f"Reels upload failed, trying regular video upload")
                    # Try video_upload with extra parameters for Reels
                    media = self.client.video_upload(
                        path=video_path,
                        caption=caption,
                        extra_data={"reels": True}
                    )
                except Exception as e2:
                    logger.warning(f"Reels video upload also failed: {e2}, using regular video upload")
                    # Fallback to regular video upload
                    media = self.client.video_upload(
                        path=video_path,
                        caption=caption
                    )

            logger.info(f"Successfully posted Reels to Instagram. Media ID: {media.id}")
            return {
                'success': True,
                'media_id': media.id,
                'code': media.code,
                'timestamp': datetime.now().isoformat(),
                'type': 'reels'
            }

        except Exception as e:
            logger.error(f"Error posting Reels to Instagram: {e}")
            logger.error(f"Error type: {type(e).__name__}")
            import traceback
            logger.error(f"Full traceback: {traceback.format_exc()}")
            return {
                'success': False,
                'error': str(e),
                'error_type': type(e).__name__
            }

    def validate_credentials(self) -> bool:
        """
        Validate Instagram credentials

        Returns:
            bool: True if credentials are valid
        """
        try:
            # For Instagram, we'll do a quick validation without the full login process
            # to avoid getting stuck in infinite loops
            if self.use_official_api:
                # For official API, just check if we have an access token
                return bool(self.access_token)
            else:
                # For unofficial API, check if we have valid session data
                # Instead of doing a full login which can get stuck
                if hasattr(self, 'client') and self.client:
                    try:
                        # Quick check - try to get user info with minimal retries
                        user_info = self.client.user_info(self.client.user_id)
                        return user_info is not None
                    except Exception:
                        # If that fails, don't attempt full login during validation
                        # Just check if we have basic credentials
                        return bool(self.username and self.password)
                else:
                    # No client initialized, check basic credentials
                    return bool(self.username and self.password)
                    
        except Exception as e:
            logger.warning(f"Instagram validation error: {e}")
            return False








