#!/usr/bin/env python3
"""
YouTube Authentication Helper
This script helps you authenticate YouTube by running the OAuth flow locally
"""

import os
import sys
import json
from pathlib import Path

# Add the current directory to Python path
sys.path.insert(0, str(Path(__file__).parent))

from platforms.youtube import YouTubeAutomation

def main():
    print("🎬 YouTube Authentication Helper")
    print("=" * 50)
    
    # Check if client secrets file exists
    client_secrets_file = "config/youtube_client_secrets.json"
    if not os.path.exists(client_secrets_file):
        print(f"❌ Client secrets file not found: {client_secrets_file}")
        print("Please download it from Google Cloud Console")
        return False
    
    print(f"✅ Found client secrets file: {client_secrets_file}")
    
    # Initialize YouTube automation
    youtube = YouTubeAutomation(client_secrets_file, "config/youtube_credentials.json")
    
    print("\n🔐 Starting YouTube OAuth authentication...")
    print("📝 This will open a browser window for you to authenticate")
    print("🌐 Please follow these steps:")
    print("   1. A browser window will open")
    print("   2. Sign in to your Google account")
    print("   3. Grant permissions to your YouTube channel")
    print("   4. Copy the authorization code from the browser")
    print("   5. Paste it back in this terminal")
    print("\n⏳ Starting authentication flow...")
    
    try:
        # This will trigger the OAuth flow
        result = youtube.authenticate()
        
        if result:
            print("\n✅ YouTube authentication successful!")
            print("🎉 Your YouTube channel is now connected!")
            print("📁 Credentials saved to: config/youtube_credentials.json")
            return True
        else:
            print("\n❌ YouTube authentication failed!")
            print("🔧 Please check the error messages above")
            return False
            
    except Exception as e:
        print(f"\n❌ Error during authentication: {e}")
        return False

if __name__ == "__main__":
    success = main()
    if success:
        print("\n🚀 You can now use YouTube in the application!")
    else:
        print("\n💡 Troubleshooting tips:")
        print("   • Make sure your client_secrets.json is valid")
        print("   • Check that your Google Cloud project has YouTube API enabled")
        print("   • Ensure your redirect URI includes http://localhost:8080/")
        print("   • Try running this script again")
    
    sys.exit(0 if success else 1)
