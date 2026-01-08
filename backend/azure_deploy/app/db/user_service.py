"""Simple user service - store web URLs and PDFs."""
from typing import List, Optional
import os
from app.db.supabase_client import get_supabase
from app.core.logger import setup_logger

logger = setup_logger(__name__)


class UserService:
    """Simple service for user data."""
    
    def __init__(self):
        self.supabase = get_supabase()
    
    # Web URLs
    def get_web_urls(self, user_id: str) -> List[str]:
        """Get user's web URLs."""
        try:
            result = self.supabase.table("user_web_urls").select("url").eq("user_id", user_id).execute()
            return [row["url"] for row in result.data]
        except Exception as e:
            logger.error(f"❌ Error getting web URLs: {e}")
            return []
    
    def add_web_url(self, user_id: str, url: str) -> bool:
        """Add web URL."""
        try:
            if not url.startswith(("http://", "https://")):
                url = f"https://{url}"
            
            self.supabase.table("user_web_urls").insert({
                "user_id": user_id,
                "url": url
            }).execute()
            
            logger.info(f"✅ Added web URL: {url}")
            return True
        except Exception as e:
            logger.error(f"❌ Error adding web URL: {e}")
            return False
    
    def remove_web_url(self, user_id: str, url: str) -> bool:
        """Remove web URL."""
        try:
            self.supabase.table("user_web_urls").delete().eq("user_id", user_id).eq("url", url).execute()
            logger.info(f"✅ Removed web URL: {url}")
            return True
        except Exception as e:
            logger.error(f"❌ Error removing web URL: {e}")
            return False
    
    def get_existing_pdf_ids(self, user_id: str, pdf_ids: List[str]) -> set:
        """Check which PDF IDs still exist in the database."""
        if not pdf_ids:
            return set()
        try:
            result = self.supabase.table("user_pdfs").select("id").eq("user_id", user_id).in_("id", pdf_ids).execute()
            existing_ids = {row["id"] for row in result.data}
            logger.info(f"✅ Found {len(existing_ids)}/{len(pdf_ids)} PDFs still exist in database")
            return existing_ids
        except Exception as e:
            logger.error(f"❌ Error checking PDF IDs: {e}")
            # If error, return empty set to be safe (filter out all)
            return set()
    
    # PDFs
    def get_pdfs(self, user_id: str) -> List[dict]:
        """Get user's PDFs."""
        try:
            result = self.supabase.table("user_pdfs").select("*").eq("user_id", user_id).order("created_at", desc=True).execute()
            return result.data
        except Exception as e:
            logger.error(f"❌ Error getting PDFs: {e}")
            return []
    
    def add_pdf(self, user_id: str, pdf_name: str, pdf_path: str, status: str = "uploaded") -> Optional[str]:
        """Add PDF record. Returns PDF ID if successful."""
        try:
            result = self.supabase.table("user_pdfs").insert({
                "user_id": user_id,
                "pdf_name": pdf_name,
                "pdf_path": pdf_path,
                "status": status
            }).execute()
            
            if result.data:
                pdf_id = result.data[0]["id"]
                logger.info(f"✅ Added PDF: {pdf_name} (ID: {pdf_id})")
                return pdf_id
            return None
        except Exception as e:
            logger.error(f"❌ Error adding PDF: {e}")
            return None
    
    def update_pdf_status(self, user_id: str, pdf_name: str, status: str) -> bool:
        """Update PDF status."""
        try:
            self.supabase.table("user_pdfs").update({
                "status": status,
                "updated_at": "now()"
            }).eq("user_id", user_id).eq("pdf_name", pdf_name).execute()
            
            logger.info(f"✅ Updated PDF status: {pdf_name} -> {status}")
            return True
        except Exception as e:
            logger.error(f"❌ Error updating PDF status: {e}")
            return False
    
    def clear_all_resources(self, user_id: str) -> bool:
        """Clear all user resources (PDFs, web URLs, and Pinecone embeddings)."""
        try:
            # Delete all Pinecone embeddings for this user
            try:
                from app.services.pinecone_store import pinecone_store
                pinecone_store.delete_by_user(user_id)
                logger.info(f"✅ Deleted all Pinecone embeddings for user: {user_id}")
            except Exception as e:
                logger.warning(f"⚠️  Failed to delete Pinecone embeddings: {e}")
                # Continue with file and DB deletion even if Pinecone deletion fails
            
            # Get all PDFs to delete files
            pdfs = self.get_pdfs(user_id)
            for pdf in pdfs:
                self.delete_pdf_file(pdf["pdf_path"])
            
            # Delete all PDFs from DB
            self.supabase.table("user_pdfs").delete().eq("user_id", user_id).execute()
            
            # Delete all web URLs
            self.supabase.table("user_web_urls").delete().eq("user_id", user_id).execute()
            
            logger.info(f"✅ Cleared all resources for user {user_id}")
            return True
        except Exception as e:
            logger.error(f"❌ Error clearing resources: {e}")
            return False
    
    def delete_pdf(self, user_id: str, pdf_id: str) -> bool:
        """Delete a specific PDF (file, DB record, and Pinecone embeddings)."""
        try:
            # Get PDF info first
            result = self.supabase.table("user_pdfs").select("*").eq("id", pdf_id).eq("user_id", user_id).execute()
            
            if not result.data:
                logger.warning(f"PDF not found: {pdf_id}")
                return False
            
            pdf = result.data[0]
            pdf_path = pdf["pdf_path"]
            pdf_name = pdf["pdf_name"]
            
            # Delete from Pinecone (embeddings) first - using PDF ID to target only this PDF's embeddings
            try:
                from app.services.pinecone_store import pinecone_store
                pinecone_store.delete_by_pdf_id(pdf_id=pdf_id, user_id=user_id)
                logger.info(f"✅ Deleted Pinecone embeddings for PDF ID: {pdf_id}")
            except Exception as e:
                logger.warning(f"⚠️  Failed to delete Pinecone embeddings: {e}")
                # Continue with file and DB deletion even if Pinecone deletion fails
            
            # Delete file
            self.delete_pdf_file(pdf_path)
            
            # Delete from DB
            self.supabase.table("user_pdfs").delete().eq("id", pdf_id).eq("user_id", user_id).execute()
            
            logger.info(f"✅ Deleted PDF: {pdf_name} (ID: {pdf_id})")
            return True
        except Exception as e:
            logger.error(f"❌ Error deleting PDF: {e}")
            return False
    
    def delete_pdf_file(self, pdf_path: str) -> None:
        """Delete PDF file from disk."""
        import os
        try:
            if os.path.exists(pdf_path):
                os.remove(pdf_path)
                logger.info(f"✅ Deleted file: {pdf_path}")
        except Exception as e:
            logger.error(f"❌ Error deleting file {pdf_path}: {e}")
    
    def delete_web_url(self, user_id: str, url: str) -> bool:
        """Delete a specific web URL."""
        try:
            self.supabase.table("user_web_urls").delete().eq("user_id", user_id).eq("url", url).execute()
            logger.info(f"✅ Deleted web URL: {url}")
            return True
        except Exception as e:
            logger.error(f"❌ Error deleting web URL: {e}")
            return False


# Global instance
user_service = UserService()
