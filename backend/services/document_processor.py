"""Document processing service with proper error handling."""
import os
from pathlib import Path
from typing import Dict, List
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.documents import Document

from services.vector_store import vector_store_service
from core.logging import get_logger
from core.exceptions import DocumentProcessingError
from config import settings

logger = get_logger(__name__)


class DocumentProcessor:
    """Service for processing documents."""
    
    def __init__(self):
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=settings.chunk_size,
            chunk_overlap=settings.chunk_overlap,
            length_function=len,
        )
        self.temp_dir = Path(settings.temp_upload_dir)
        self.temp_dir.mkdir(exist_ok=True)
    
    async def process_pdf(
        self,
        doc_id: str,
        file_path: str,
        status_dict: Dict
    ) -> None:
        """Process a PDF document."""
        try:
            # Update status: loading
            status_dict[doc_id] = {
                "status": "chunking",
                "progress": 10,
                "message": "Loading PDF document..."
            }
            
            # Load PDF
            loader = PyPDFLoader(file_path)
            documents = loader.load()
            
            if not documents:
                raise DocumentProcessingError("PDF appears to be empty or unreadable")
            
            # Update status: chunking
            status_dict[doc_id] = {
                "status": "chunking",
                "progress": 30,
                "message": f"Splitting {len(documents)} pages into chunks..."
            }
            
            # Split into chunks
            chunks = self.text_splitter.split_documents(documents)
            
            # Add metadata to chunks
            for i, chunk in enumerate(chunks):
                chunk.metadata.update({
                    "doc_id": doc_id,
                    "chunk_index": i,
                    "source_type": "pdf",
                    "source": os.path.basename(file_path)
                })
                # Preserve page number if available
                if "page" not in chunk.metadata:
                    chunk.metadata["page"] = None
            
            # Update status: embedding
            status_dict[doc_id] = {
                "status": "embedding",
                "progress": 50,
                "message": f"Creating embeddings for {len(chunks)} chunks..."
            }
            
            # Add to vector store
            vector_store_service.add_documents(chunks)
            
            # Update status: ready
            status_dict[doc_id] = {
                "status": "ready",
                "progress": 100,
                "message": f"Document processed successfully. {len(chunks)} chunks created."
            }
            
            logger.info(f"Successfully processed PDF: {doc_id} ({len(chunks)} chunks)")
            
            # Clean up temp file
            self._cleanup_file(file_path)
            
        except Exception as e:
            logger.error(f"Error processing PDF {doc_id}: {e}", exc_info=True)
            status_dict[doc_id] = {
                "status": "error",
                "progress": 0,
                "message": f"Error processing document: {str(e)}"
            }
            self._cleanup_file(file_path)
            raise DocumentProcessingError(f"Failed to process PDF: {str(e)}")
    
    def _cleanup_file(self, file_path: str) -> None:
        """Clean up temporary file."""
        try:
            if os.path.exists(file_path):
                os.remove(file_path)
                logger.debug(f"Cleaned up temp file: {file_path}")
        except Exception as e:
            logger.warning(f"Failed to cleanup file {file_path}: {e}")
