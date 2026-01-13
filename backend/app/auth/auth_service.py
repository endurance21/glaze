"""Simple authentication service - just email, name, password in Supabase table."""
from typing import Optional
import bcrypt
from app.db.supabase_client import get_supabase
from app.core.logger import setup_logger
import uuid

logger = setup_logger(__name__)


def truncate_password_to_72_bytes(password: str) -> str:
    """
    Truncate password to exactly 72 bytes or less for bcrypt.
    Bcrypt has a hard limit of 72 bytes.
    """
    password_bytes = password.encode('utf-8')
    if len(password_bytes) <= 72:
        return password
    
    # Truncate to 72 bytes
    truncated_bytes = password_bytes[:72]
    
    # Remove any incomplete UTF-8 sequences at the end
    # (continuation bytes that don't have a leading byte)
    while truncated_bytes and (truncated_bytes[-1] & 0x80) and not (truncated_bytes[-1] & 0x40):
        truncated_bytes = truncated_bytes[:-1]
    
    # Decode and verify it's <= 72 bytes
    password = truncated_bytes.decode('utf-8', errors='ignore')
    
    # Final safety check - if still too long, truncate more aggressively
    final_bytes = password.encode('utf-8')
    if len(final_bytes) > 72:
        # Last resort: take first 72 bytes and decode
        password = password_bytes[:72].decode('utf-8', errors='ignore')
        # If that still fails, just take first 72 ASCII chars
        if len(password.encode('utf-8')) > 72:
            password = password[:72]
    
    return password


class AuthService:
    """Simple auth - just store email, name, password in users table."""
    
    def __init__(self):
        self.supabase = get_supabase()
    
    def _hash_password(self, password: str) -> str:
        """Hash password (bcrypt limit is 72 bytes)."""
        # Truncate password to 72 bytes before hashing
        password = truncate_password_to_72_bytes(password)
        
        # Double-check it's <= 72 bytes
        password_bytes = password.encode('utf-8')
        if len(password_bytes) > 72:
            logger.warning(f"Password still too long after truncation: {len(password_bytes)} bytes, forcing truncation")
            password_bytes = password_bytes[:72]
            password = password_bytes.decode('utf-8', errors='ignore')
        
        # Use bcrypt directly (more reliable than passlib for this)
        password_bytes = password.encode('utf-8')
        if len(password_bytes) > 72:
            password_bytes = password_bytes[:72]
        
        salt = bcrypt.gensalt()
        hashed = bcrypt.hashpw(password_bytes, salt)
        return hashed.decode('utf-8')
    
    def _verify_password(self, plain_password: str, hashed_password: str) -> bool:
        """Verify password (bcrypt limit is 72 bytes)."""
        # Truncate to match hashing behavior
        plain_password = truncate_password_to_72_bytes(plain_password)
        
        # Double-check
        password_bytes = plain_password.encode('utf-8')
        if len(password_bytes) > 72:
            password_bytes = password_bytes[:72]
        
        # Use bcrypt directly
        try:
            return bcrypt.checkpw(password_bytes, hashed_password.encode('utf-8'))
        except Exception as e:
            logger.error(f"Password verification error: {e}")
            return False
    
    async def sign_up(self, email: str, password: str, name: str) -> dict:
        """Sign up - just store in users table."""
        try:
            # Check if email exists
            existing = self.supabase.table("users").select("id").eq("email", email).execute()
            if existing.data:
                raise ValueError("Email already exists")
            
            # Hash password (truncation happens inside _hash_password)
            password_hash = self._hash_password(password)
            
            # Create user
            user_data = {
                "email": email,
                "name": name,
                "password_hash": password_hash
            }
            
            result = self.supabase.table("users").insert(user_data).execute()
            
            if not result.data:
                raise ValueError("Failed to create user")
            
            user = result.data[0]
            logger.info(f"✅ User signed up: {email}")
            
            return {
                "user": {
                    "id": user["id"],
                    "email": user["email"],
                    "name": user["name"]
                },
                "session": {
                    "access_token": user["id"],  # Simple - just use user ID as token
                    "token_type": "bearer"
                }
            }
        except Exception as e:
            logger.error(f"❌ Sign up error: {e}", exc_info=True)
            raise
    
    async def sign_in(self, email: str, password: str) -> dict:
        """Sign in - check email and password."""
        try:
            # Get user by email
            result = self.supabase.table("users").select("*").eq("email", email).execute()
            
            if not result.data:
                raise ValueError("Invalid email or password")
            
            user = result.data[0]
            
            # Verify password (truncation happens inside _verify_password)
            if not self._verify_password(password, user["password_hash"]):
                raise ValueError("Invalid email or password")
            
            logger.info(f"✅ User signed in: {email}")
            
            return {
                "user": {
                    "id": user["id"],
                    "email": user["email"],
                    "name": user["name"]
                },
                "session": {
                    "access_token": user["id"],  # Simple - just use user ID as token
                    "token_type": "bearer"
                }
            }
        except Exception as e:
            logger.error(f"❌ Sign in error: {e}", exc_info=True)
            raise ValueError("Invalid email or password")
    
    async def get_user(self, user_id: str) -> Optional[dict]:
        """Get user by ID."""
        try:
            result = self.supabase.table("users").select("*").eq("id", user_id).execute()
            
            if result.data:
                user = result.data[0]
                return {
                    "id": user["id"],
                    "email": user["email"],
                    "name": user["name"]
                }
            return None
        except Exception as e:
            logger.error(f"❌ Get user error: {e}")
            return None
    
    async def sign_in_with_google(self) -> dict:
        """Generate Google OAuth URL using Supabase."""
        try:
            from app.config import settings
            
            # Get redirect URL from settings
            redirect_url = settings.auth_redirect_url
            
            # Supabase generates the OAuth URL
            # We need to construct it manually since we're using the REST API
            supabase_url = settings.supabase_url.rstrip('/')
            
            # Supabase Google OAuth URL format
            oauth_url = f"{supabase_url}/auth/v1/authorize?provider=google&redirect_to={redirect_url}"
            
            logger.info(f"✅ Generated Google OAuth URL")
            
            return {
                "url": oauth_url
            }
        except Exception as e:
            logger.error(f"❌ Google OAuth URL generation error: {e}", exc_info=True)
            raise


# Global instance
auth_service = AuthService()
