"""Entry point for the backend."""
import uvicorn
from app.config import settings

if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        reload=True,
        timeout_keep_alive=600,  # 10 minute keep-alive for large uploads
        timeout_graceful_shutdown=30
    )
