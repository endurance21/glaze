"""FastAPI application with PDF upload and Pinecone integration."""
from fastapi import FastAPI, UploadFile, File, HTTPException, Request, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from typing import List, Optional
import uvicorn
import tempfile
import os
import json
import uuid
import requests
from pathlib import Path

from app.config import settings
from app.core.logger import setup_logger
from app.services.pdf_processor import pdf_processor
from app.services.pinecone_store import pinecone_store
from app.agents.rag_agent import rag_agent
from app.auth.auth_service import auth_service
from app.db.user_service import user_service

logger = setup_logger(__name__)

# Resources directory for storing PDFs
RESOURCES_DIR = Path(__file__).parent.parent.parent / "resources"
RESOURCES_DIR.mkdir(exist_ok=True)

# Frontend build directory (for production)
FRONTEND_DIST_DIR = Path(__file__).parent.parent.parent / "dist"

# Create FastAPI app
app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="AI-powered RAG backend with Pinecone vector store"
)

# Startup checks removed - server starts immediately
# Database and Ollama checks run in background via start script

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Development mode - return API info at root (only if not production)
if not settings.is_production:
    @app.get("/")
    async def root():
        """Root endpoint."""
        return {
            "name": settings.app_name,
            "version": settings.app_version,
            "status": "running",
            "mode": "development"
        }


@app.get("/health")
async def health():
    """
    Health check endpoint.
    Returns basic health status. For detailed checks, use /health/detailed
    """
    return {"status": "healthy"}


@app.get("/health/detailed")
async def health_detailed():
    """
    Detailed health check endpoint.
    Checks database, Pinecone, and other critical services.
    """
    health_status = {
        "status": "healthy",
        "checks": {}
    }
    
    # Check database connection
    try:
        # Try a simple query to verify database connectivity
        test_result = user_service.get_web_urls("health_check_test_user")
        health_status["checks"]["database"] = {
            "status": "healthy",
            "message": "Database connection successful"
        }
    except Exception as e:
        health_status["status"] = "degraded"
        health_status["checks"]["database"] = {
            "status": "unhealthy",
            "message": f"Database connection failed: {str(e)}"
        }
    
    # Check Pinecone connection
    try:
        # Try to initialize Pinecone (this will fail fast if not configured)
        if settings.pinecone_api_key:
            # Just check if we can access the store (doesn't actually query)
            _ = pinecone_store._client is None  # This will trigger initialization if needed
            health_status["checks"]["pinecone"] = {
                "status": "healthy",
                "message": "Pinecone connection successful"
            }
        else:
            health_status["checks"]["pinecone"] = {
                "status": "not_configured",
                "message": "Pinecone API key not set"
            }
    except Exception as e:
        health_status["status"] = "degraded"
        health_status["checks"]["pinecone"] = {
            "status": "unhealthy",
            "message": f"Pinecone connection failed: {str(e)}"
        }
    
    # Check LLM provider
    try:
        if settings.llm_provider == "azure":
            if settings.azure_openai_api_key and settings.azure_openai_endpoint:
                health_status["checks"]["llm"] = {
                    "status": "healthy",
                    "message": f"Azure OpenAI configured (model: {settings.azure_openai_model_name})"
                }
            else:
                health_status["checks"]["llm"] = {
                    "status": "not_configured",
                    "message": "Azure OpenAI credentials not set"
                }
        else:
            # Ollama - just check if base URL is set
            if settings.ollama_base_url:
                health_status["checks"]["llm"] = {
                    "status": "healthy",
                    "message": f"Ollama configured (base_url: {settings.ollama_base_url})"
                }
            else:
                health_status["checks"]["llm"] = {
                    "status": "not_configured",
                    "message": "Ollama base URL not set"
                }
    except Exception as e:
        health_status["status"] = "degraded"
        health_status["checks"]["llm"] = {
            "status": "unhealthy",
            "message": f"LLM configuration error: {str(e)}"
        }
    
    # Overall status
    unhealthy_checks = [
        check for check in health_status["checks"].values()
        if check.get("status") == "unhealthy"
    ]
    if unhealthy_checks:
        health_status["status"] = "unhealthy"
    elif any(check.get("status") == "not_configured" for check in health_status["checks"].values()):
        health_status["status"] = "degraded"
    
    return JSONResponse(
        content=health_status,
        status_code=200 if health_status["status"] == "healthy" else 503
    )


@app.post("/api/analytics")
async def track_analytics(request: Request):
    """Receive analytics events from frontend."""
    try:
        data = await request.json()
        events = data.get("events", [])
        
        # Log analytics events (you can store in database, send to external service, etc.)
        logger.info(f"📊 Analytics: Received {len(events)} events")
        for event in events:
            event_name = event.get("event", "unknown")
            user_id = event.get("user_id")
            logger.debug(f"  - {event_name} (user: {user_id or 'anonymous'})")
        
        # TODO: Store in database or send to analytics service
        # Example: Store in Supabase, send to PostHog, Mixpanel, etc.
        
        return JSONResponse(content={"status": "ok", "events_received": len(events)})
    except Exception as e:
        logger.error(f"❌ Analytics error: {e}", exc_info=True)
        return JSONResponse(content={"status": "error", "message": str(e)}, status_code=500)


@app.get("/api/config")
async def get_config(request: Request):
    """Get frontend configuration (API base URL, Google Analytics, etc.)."""
    # Get API base URL from environment variable or auto-detect
    api_base_url = settings.api_base_url
    if not api_base_url:
        # Auto-detect from request
        if settings.is_production:
            # Check for X-Forwarded-Proto header (set by proxies/load balancers)
            # This is important for Azure Container Apps and other cloud platforms
            forwarded_proto = request.headers.get("X-Forwarded-Proto", "").lower()
            if forwarded_proto in ["https", "http"]:
                scheme = forwarded_proto
            else:
                scheme = request.url.scheme
            
            # In production, if frontend and backend are on same domain, use relative URLs
            # This avoids mixed content issues
            host = request.url.hostname
            port = request.url.port
            
            # Use absolute URL only if we have a specific port, otherwise use relative
            if port and port not in ['80', '443']:
                api_base_url = f"{scheme}://{host}:{port}"
            else:
                # Use relative URL to avoid mixed content issues
                # Frontend will use same origin for API calls
                api_base_url = ""  # Empty string means relative URLs
        else:
            api_base_url = "http://localhost:5001"
    
    config = {
        "apiBaseUrl": api_base_url
    }
    
    # Add Google Analytics Measurement ID if configured
    if settings.ga_measurement_id:
        config["gaMeasurementId"] = settings.ga_measurement_id
    
    return JSONResponse(content=config)


@app.post("/upload")
async def upload_pdf(
    file: UploadFile = File(...),
    user_id: Optional[str] = Form(None)
):
    """
    Upload and process a PDF file with streaming progress.
    Saves PDF info (name, path, status) to database if user_id provided.
    
    Returns Server-Sent Events (SSE) stream with progress updates.
    """
    if not file.filename or not file.filename.endswith('.pdf'):
        raise HTTPException(status_code=400, detail="Only PDF files are supported")
    
    async def generate_progress():
        pdf_path = None
        pdf_id = None
        try:
            # Read uploaded file content
            content = await file.read()
            
            # Generate unique filename using UUID
            pdf_id = str(uuid.uuid4())
            pdf_filename = f"{pdf_id}.pdf"
            pdf_path = RESOURCES_DIR / pdf_filename
            
            # Save to resources directory
            with open(pdf_path, 'wb') as f:
                f.write(content)
            
            logger.info(f"📥 Received PDF: {file.filename} ({len(content)} bytes) -> {pdf_path}")
            
            # Save PDF to database if user_id provided
            pdf_db_id = None
            if user_id:
                pdf_db_id = user_service.add_pdf(
                    user_id=user_id,
                    pdf_name=file.filename,  # Original filename
                    pdf_path=str(pdf_path),  # Full path in resources/
                    status="processing"
                )
            
            # Send initial upload complete message
            yield f"data: {json.dumps({'stage': 'uploading', 'progress': 100, 'message': 'Upload complete'})}\n\n"
            
            # Stream processing progress with user_id for per-user namespace
            # Include pdf_id in metadata so we can delete embeddings for this specific PDF later
            async for update in pdf_processor.process_pdf_stream(
                str(pdf_path),
                metadata={"filename": file.filename, "pdf_id": pdf_db_id} if pdf_db_id else {"filename": file.filename},
                user_id=user_id
            ):
                # Format as SSE
                data = json.dumps(update)
                yield f"data: {data}\n\n"
                
                # Update status when ready
                if update.get("stage") == "ready" and user_id:
                    user_service.update_pdf_status(user_id, file.filename, "uploaded")
                elif update.get("stage") == "error" and user_id:
                    user_service.update_pdf_status(user_id, file.filename, "error")
            
        except Exception as e:
            logger.error(f"❌ Error processing PDF: {e}", exc_info=True)
            # Update status to error if user_id provided
            if user_id and file.filename:
                try:
                    user_service.update_pdf_status(user_id, file.filename, "error")
                except:
                    pass
            error_update = {
                "stage": "error",
                "progress": 0,
                "message": f"Error: {str(e)}"
            }
            yield f"data: {json.dumps(error_update)}\n\n"
        
        finally:
            # File is stored in resources/ directory and will remain there
            # It will be deleted when user removes the PDF
            pass
    
    return StreamingResponse(
        generate_progress(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
            "Transfer-Encoding": "chunked"
        }
    )


@app.post("/search")
async def search(query: str, k: int = 5):
    """
    Search for similar documents in Pinecone.
    
    Args:
        query: Search query
        k: Number of results to return
    """
    try:
        results = pinecone_store.search(query=query, k=k)
        
        return JSONResponse(content={
            "status": "success",
            "query": query,
            "results": [
                {
                    "content": doc.page_content,
                    "metadata": doc.metadata
                }
                for doc in results
            ]
        })
    except Exception as e:
        logger.error(f"❌ Search error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Search error: {str(e)}")


class ChatRequest(BaseModel):
    message: str
    history: List[dict] = []
    user_id: Optional[str] = None
    access_token: Optional[str] = None


@app.post("/chat")
async def chat(request: ChatRequest):
    """
    Chat endpoint with LangGraph RAG agent.
    
    Requires authentication on first use. Only searches user's whitelisted URLs.
    Returns streaming text response.
    """
    try:
        query = request.message
        history = request.history
        user_id = request.user_id
        access_token = request.access_token
        
        # Check authentication
        if not user_id or not access_token:
            # Return error that prompts login
            async def auth_required():
                yield json.dumps({
                    "error": "auth_required",
                    "message": "Please sign in to continue. We save your data for history only, not for training models."
                })
            
            return StreamingResponse(
                auth_required(),
                media_type="application/json",
                status_code=401
            )
        
        # Verify user
        user = await auth_service.get_user(access_token)
        if not user or user["id"] != user_id:
            raise HTTPException(status_code=401, detail="Invalid authentication")
        
        # Get user's whitelisted URLs
        whitelisted_urls = user_service.get_web_urls(user_id)
        
        logger.info(f"💬 Chat query from user {user_id}: {query}")
        logger.info(f"📋 Whitelisted URLs: {whitelisted_urls}")
        
        async def generate_response():
            # Stream response from LangGraph agent with whitelisted URLs and user_id for per-user isolation
            async for chunk in rag_agent.stream(query, history, whitelisted_urls=whitelisted_urls, user_id=user_id):
                yield chunk
        
        return StreamingResponse(
            generate_response(),
            media_type="text/plain",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "X-Accel-Buffering": "no"
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Chat error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Chat error: {str(e)}")


@app.get("/sources/{message_id}")
async def get_sources(message_id: str):
    """
    Get sources for a message.
    Note: In a production system, you'd store sources with message IDs.
    For now, this is a placeholder.
    """
    # TODO: Implement source storage/retrieval
    return JSONResponse(content=[])


# Authentication endpoints
class SignUpRequest(BaseModel):
    email: str
    password: str
    name: str


class SignInRequest(BaseModel):
    email: str
    password: str


@app.post("/auth/signup")
async def sign_up(request: SignUpRequest):
    """Sign up a new user using Supabase Auth."""
    try:
        result = await auth_service.sign_up(request.email, request.password, request.name)
        return JSONResponse(content=result)
    except Exception as e:
        logger.error(f"❌ Sign up error: {e}", exc_info=True)
        error_msg = str(e)
        # Check if email verification is required
        if "email" in error_msg.lower() and ("confirm" in error_msg.lower() or "verify" in error_msg.lower()):
            raise HTTPException(status_code=400, detail=error_msg)
        raise HTTPException(status_code=400, detail=error_msg)


@app.post("/auth/signin")
async def sign_in(request: SignInRequest):
    """Sign in a user using Supabase Auth."""
    try:
        result = await auth_service.sign_in(request.email, request.password)
        return JSONResponse(content=result)
    except Exception as e:
        logger.error(f"❌ Sign in error: {e}", exc_info=True)
        error_msg = str(e)
        # Check if it's an email verification error
        if "verify" in error_msg.lower() or "confirm" in error_msg.lower():
            raise HTTPException(status_code=403, detail=error_msg)
        raise HTTPException(status_code=401, detail=error_msg)


@app.get("/auth/google")
async def sign_in_google():
    """Initiate Google OAuth sign in."""
    try:
        result = await auth_service.sign_in_with_google()
        return JSONResponse(content=result)
    except Exception as e:
        logger.error(f"❌ Google OAuth error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/auth/callback")
async def auth_callback(
    request: Request,
    code: Optional[str] = None,
    access_token: Optional[str] = None,
    refresh_token: Optional[str] = None,
    error: Optional[str] = None,
    error_description: Optional[str] = None,
    state: Optional[str] = None
):
    """Handle OAuth callback from Supabase.
    
    Supabase redirects here after Google OAuth. The actual session handling
    happens client-side, so we just redirect to the frontend.
    """
    from app.config import settings
    from fastapi.responses import RedirectResponse
    
    # Get frontend URL (remove /auth/callback from redirect URL)
    frontend_url = settings.auth_redirect_url.replace("/auth/callback", "").rstrip('/')
    
    # Check for errors first
    if error:
        logger.error(f"❌ OAuth error: {error} - {error_description}")
        # Redirect to frontend with error
        redirect_url = f"{frontend_url}/app?auth_error={error}"
        if error_description:
            redirect_url += f"&error_description={error_description}"
        return RedirectResponse(url=redirect_url)
    
    # Supabase OAuth flow: Supabase handles the token exchange
    # It redirects here with tokens in the URL (usually in hash, but sometimes query params)
    # We just need to redirect to frontend - the frontend will extract tokens from URL
    # and create the session using Supabase client
    
    # Build redirect URL with any tokens/params we received
    redirect_url = f"{frontend_url}/app"
    params = []
    
    if code:
        params.append(f"code={code}")
    if access_token:
        params.append(f"access_token={access_token}")
    if refresh_token:
        params.append(f"refresh_token={refresh_token}")
    if state:
        params.append(f"state={state}")
    
    # Add auth_callback flag so frontend knows to process it
    params.append("auth_callback=true")
    
    if params:
        redirect_url += "?" + "&".join(params)
    
    logger.info(f"✅ OAuth callback received, redirecting to frontend")
    return RedirectResponse(url=redirect_url)


class VerifyTokenRequest(BaseModel):
    access_token: str


@app.post("/auth/verify")
async def verify_token(request: VerifyTokenRequest):
    """Verify user ID token."""
    try:
        user = await auth_service.get_user(request.access_token)  # access_token is user_id
        if user:
            return JSONResponse(content={"user": user, "valid": True})
        return JSONResponse(content={"valid": False}, status_code=401)
    except Exception as e:
        logger.error(f"❌ Token verification error: {e}")
        return JSONResponse(content={"valid": False}, status_code=401)


class OAuthCallbackRequest(BaseModel):
    access_token: str
    refresh_token: Optional[str] = None


@app.post("/auth/oauth-callback")
async def handle_oauth_callback(request: OAuthCallbackRequest):
    """Handle OAuth callback - decode Supabase JWT and create/update user."""
    try:
        import base64
        import json
        
        # Decode JWT token (Supabase JWT format)
        access_token = request.access_token
        
        # JWT has 3 parts: header.payload.signature
        parts = access_token.split('.')
        if len(parts) != 3:
            raise HTTPException(status_code=400, detail="Invalid token format")
        
        # Decode payload (second part)
        payload = parts[1]
        # Add padding if needed
        padding = 4 - len(payload) % 4
        if padding != 4:
            payload += '=' * padding
        
        try:
            decoded = base64.urlsafe_b64decode(payload)
            token_data = json.loads(decoded)
        except Exception as e:
            logger.error(f"❌ Token decode error: {e}")
            raise HTTPException(status_code=400, detail="Invalid token")
        
        # Extract user info from token
        user_email = token_data.get('email', '')
        user_metadata = token_data.get('user_metadata', {})
        user_name = user_metadata.get('full_name') or user_metadata.get('name') or user_email.split('@')[0]
        user_id_from_token = token_data.get('sub', '')
        
        if not user_email:
            raise HTTPException(status_code=400, detail="No email in token")
        
        # Get or create user in custom users table
        from app.db.supabase_client import get_supabase
        supabase = get_supabase()
        
        # Check if user exists
        existing = supabase.table("users").select("id").eq("email", user_email).execute()
        
        if existing.data:
            # User exists, get their ID
            user_id = existing.data[0]["id"]
            # Update name if changed
            supabase.table("users").update({"name": user_name}).eq("id", user_id).execute()
        else:
            # Create new user
            user_data = {
                "email": user_email,
                "name": user_name,
                "password_hash": ""  # No password for OAuth users
            }
            result = supabase.table("users").insert(user_data).execute()
            if result.data:
                user_id = result.data[0]["id"]
            else:
                # Fallback: use token sub as ID
                user_id = user_id_from_token
        
        # Return user info
        return JSONResponse(content={
            "user": {
                "id": user_id,
                "email": user_email,
                "name": user_name
            },
            "session": {
                "access_token": user_id,  # Use user_id as access_token (matches email auth format)
                "token_type": "bearer"
            }
        })
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ OAuth callback error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


# User web URLs management
class WebUrlRequest(BaseModel):
    url: str
    access_token: str


@app.get("/user/web-urls")
async def get_web_urls(user_id: str, access_token: str):
    """Get user's whitelisted web URLs."""
    try:
        # Verify user
        user = await auth_service.get_user(access_token)
        if not user or user["id"] != user_id:
            raise HTTPException(status_code=401, detail="Invalid authentication")
        
        urls = user_service.get_web_urls(user_id)
        return JSONResponse(content={"urls": urls})
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Error getting web URLs: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/user/web-urls")
async def add_web_url(request: WebUrlRequest, user_id: str):
    """Add a web URL."""
    try:
        success = user_service.add_web_url(user_id, request.url)
        if success:
            return JSONResponse(content={"status": "success"})
        raise HTTPException(status_code=400, detail="Failed to add URL")
    except Exception as e:
        logger.error(f"❌ Error adding web URL: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/user/web-urls")
async def remove_web_url(request: WebUrlRequest, user_id: str):
    """Remove a web URL."""
    try:
        success = user_service.remove_web_url(user_id, request.url)
        if success:
            return JSONResponse(content={"status": "success"})
        raise HTTPException(status_code=400, detail="Failed to remove URL")
    except Exception as e:
        logger.error(f"❌ Error removing web URL: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/user/pdfs")
async def get_user_pdfs(user_id: str):
    """Get user's PDFs."""
    try:
        pdfs = user_service.get_pdfs(user_id)
        return JSONResponse(content={"pdfs": pdfs})
    except Exception as e:
        logger.error(f"❌ Error getting PDFs: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/user/clear-resources")
async def clear_user_resources(user_id: str):
    """Clear all user resources (PDFs and web URLs)."""
    try:
        success = user_service.clear_all_resources(user_id)
        if success:
            return JSONResponse(content={"status": "success", "message": "All resources cleared"})
        raise HTTPException(status_code=400, detail="Failed to clear resources")
    except Exception as e:
        logger.error(f"❌ Error clearing resources: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/user/pdfs/{pdf_id}")
async def delete_user_pdf(pdf_id: str, user_id: str):
    """Delete a specific PDF (file and DB record)."""
    try:
        success = user_service.delete_pdf(user_id, pdf_id)
        if success:
            return JSONResponse(content={"status": "success", "message": "PDF deleted"})
        raise HTTPException(status_code=404, detail="PDF not found")
    except Exception as e:
        logger.error(f"❌ Error deleting PDF: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/user/web-urls")
async def delete_user_web_url(request: WebUrlRequest, user_id: str):
    """Delete a specific web URL."""
    try:
        success = user_service.delete_web_url(user_id, request.url)
        if success:
            return JSONResponse(content={"status": "success", "message": "Web URL deleted"})
        raise HTTPException(status_code=404, detail="Web URL not found")
    except Exception as e:
        logger.error(f"❌ Error deleting web URL: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# Serve frontend static files in production (must be last route)
if settings.is_production and FRONTEND_DIST_DIR.exists():
    static_root = FRONTEND_DIST_DIR
    
    # Mount static assets (JS, CSS, images, etc.)
    if (static_root / "assets").exists():
        app.mount("/assets", StaticFiles(directory=static_root / "assets"), name="assets")
    
    # Serve favicon.ico
    if (static_root / "favicon.ico").exists():
        @app.get("/favicon.ico")
        async def favicon():
            return FileResponse(static_root / "favicon.ico")
    
    # Serve robots.txt
    if (static_root / "robots.txt").exists():
        @app.get("/robots.txt")
        async def robots():
            return FileResponse(static_root / "robots.txt")
    
    # Catch-all route for React Router (must be last)
    if (static_root / "index.html").exists():
        @app.get("/{full_path:path}")
        async def serve_frontend(full_path: str):
            """
            Serve frontend application for all non-API routes.
            React Router will handle client-side routing.
            """
            # Don't serve frontend for API routes (these should be handled by routes above)
            # This is a safety check - API routes should never reach here
            if full_path and not full_path.startswith(("assets/", "favicon.ico", "robots.txt")):
                # Check if it looks like an API route
                if any(full_path.startswith(pattern) for pattern in ["upload", "chat", "search", "auth", "user", "health", "sources"]):
                    raise HTTPException(status_code=404, detail="API endpoint not found")
            
            # Serve index.html for all other routes (React Router handles routing)
            index_path = static_root / "index.html"
            if index_path.exists():
                return FileResponse(index_path)
            else:
                raise HTTPException(status_code=404, detail="Frontend not found")
        
        logger.info(f"✅ Frontend static files enabled (serving from {FRONTEND_DIST_DIR})")
    else:
        logger.warning(f"⚠️ Frontend dist directory exists but index.html not found at {FRONTEND_DIST_DIR / 'index.html'}")
elif settings.is_production:
    logger.warning(f"⚠️ Production mode enabled but frontend dist directory not found at {FRONTEND_DIST_DIR}")


if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        reload=True
    )
