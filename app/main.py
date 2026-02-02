"""
Social Media Automation API
Multi-user platform for automated social media posting
"""

import os
import sys
# This tells Python to look inside the current folder for modules
from fastapi import FastAPI, Depends, HTTPException, status

# Now your other imports follow...
from app.database import engine, get_db, create_tables
# ... etc
import logging
import uvicorn
from datetime import datetime
from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordBearer
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, HTMLResponse
from sqlalchemy.orm import Session

# Local imports
from app.database import engine, get_db, create_tables
from app.models import User, SocialMediaCredential, Post, PostPlatform
from app.auth import authenticate_user, create_access_token, get_current_user
from app.routers import auth, credentials, posts, platforms
from app.config import settings
# Change line 30 to use a relative import
from scripts.scheduler import start_scheduler, stop_scheduler
# Create database tables
create_tables()

app = FastAPI(
    title="Social Media Automation API",
    description="Multi-user platform for automated social media posting with AI content generation",
    version="1.0.0"
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- DIRECTORY CONFIGURATION ---
# In container: /app/app/main.py
BASE_DIR = os.path.dirname(os.path.abspath(__file__)) 
# In container: /app/
PROJECT_ROOT = os.path.dirname(BASE_DIR)

# Mount the root directory so files like styles.css or bundle.js can be served via /static/
app.mount("/static", StaticFiles(directory=PROJECT_ROOT), name="static")

# --- WEB UI ROUTE ---
@app.get("/", response_class=FileResponse)
async def serve_index():
    """Serve index.html from the root directory (/app/index.html)"""
    index_path = os.path.join(PROJECT_ROOT, "index.html")
    
    if os.path.exists(index_path):
        return FileResponse(index_path)
    
    return HTMLResponse(
        content="<h1>Web UI not found</h1><p>Ensure index.html is in the root directory.</p>", 
        status_code=404
    )

# OAuth2 scheme
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/login")

# --- LIFECYCLE EVENTS ---
@app.on_event("startup")
async def startup_event():
    print("STARTING HIVE APPLICATION...", flush=True)
    start_scheduler()
    print("Background scheduler started", flush=True)

@app.on_event("shutdown")
async def shutdown_event():
    stop_scheduler()
    print("Application shutdown complete", flush=True)

# --- LOGGING ---
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(levelname)s - %(name)s - %(message)s',
    stream=sys.stdout,
    force=True
)

# --- INCLUDE ROUTERS ---
app.include_router(auth.router, prefix="/api/auth", tags=["Authentication"])
app.include_router(credentials.router, prefix="/api/credentials", tags=["Credentials"])
app.include_router(posts.router, prefix="/api/posts", tags=["posts"])
app.include_router(platforms.router, prefix="/api/platforms", tags=["Platforms"])

# --- API ENDPOINTS ---
@app.get("/api/health")
async def health_check():
    return {"status": "healthy", "timestamp": datetime.utcnow()}

@app.get("/api/me")
async def get_current_user_info(current_user: User = Depends(get_current_user)):
    return {
        "id": current_user.id,
        "email": current_user.email,
        "full_name": current_user.full_name
    }

if __name__ == "__main__":
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)