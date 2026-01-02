"""Web scraping service with Tavily integration."""
from typing import Dict, List
from langchain_community.document_loaders import WebBaseLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.documents import Document

from services.vector_store import vector_store_service
from core.logging import get_logger
from core.exceptions import DocumentProcessingError
from config import settings

logger = get_logger(__name__)


class ScraperService:
    """Service for scraping and processing web content."""
    
    def __init__(self):
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=settings.chunk_size,
            chunk_overlap=settings.chunk_overlap,
            length_function=len,
        )
    
    async def scrape_and_process(
        self,
        doc_id: str,
        url: str,
        status_dict: Dict
    ) -> None:
        """Scrape a URL and process the content."""
        try:
            # Update status: scraping
            status_dict[doc_id] = {
                "status": "chunking",
                "progress": 20,
                "message": f"Scraping URL: {url}"
            }
            
            # Load web content
            loader = WebBaseLoader(url)
            documents = loader.load()
            
            if not documents:
                raise DocumentProcessingError(f"Failed to scrape content from {url}")
            
            # Add metadata
            for doc in documents:
                doc.metadata.update({
                    "doc_id": doc_id,
                    "source": url,
                    "source_type": "web_scrape"
                })
            
            # Update status: chunking
            status_dict[doc_id] = {
                "status": "chunking",
                "progress": 40,
                "message": f"Splitting {len(documents)} pages into chunks..."
            }
            
            # Split into chunks
            chunks = self.text_splitter.split_documents(documents)
            
            # Add chunk metadata
            for i, chunk in enumerate(chunks):
                chunk.metadata["chunk_index"] = i
            
            # Update status: embedding
            status_dict[doc_id] = {
                "status": "embedding",
                "progress": 60,
                "message": f"Creating embeddings for {len(chunks)} chunks..."
            }
            
            # Add to vector store
            vector_store_service.add_documents(chunks)
            
            # Update status: ready
            status_dict[doc_id] = {
                "status": "ready",
                "progress": 100,
                "message": f"URL scraped and processed successfully. {len(chunks)} chunks created."
            }
            
            logger.info(f"Successfully scraped and processed URL: {url} ({len(chunks)} chunks)")
            
        except Exception as e:
            logger.error(f"Error scraping URL {url}: {e}", exc_info=True)
            status_dict[doc_id] = {
                "status": "error",
                "progress": 0,
                "message": f"Error scraping URL: {str(e)}"
            }
            raise DocumentProcessingError(f"Failed to scrape URL: {str(e)}")
