"""PDF processing service - upload, chunk, and embed."""
from pathlib import Path
from typing import List, Optional, AsyncGenerator
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.documents import Document

from app.config import settings
from app.core.logger import setup_logger
from app.services.pinecone_store import pinecone_store

logger = setup_logger(__name__)


class PDFProcessor:
    """Process PDF files: load, chunk, and embed into Pinecone."""
    
    def __init__(self):
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=settings.chunk_size,
            chunk_overlap=settings.chunk_overlap,
            length_function=len,
        )
    
    async def process_pdf_stream(
        self, 
        file_path: str, 
        metadata: Optional[dict] = None,
        user_id: Optional[str] = None
    ) -> AsyncGenerator[dict, None]:
        """
        Process a PDF file with progress streaming.
        
        Yields progress updates:
        - {"stage": "chunking", "progress": 0-100, "message": "..."}
        - {"stage": "embedding", "progress": 0-100, "message": "..."}
        - {"stage": "storing", "progress": 0-100, "message": "..."}
        - {"stage": "ready", "progress": 100, "result": {...}}
        """
        try:
            # Stage 1: Loading PDF
            yield {
                "stage": "chunking",
                "progress": 0,
                "message": "Loading PDF..."
            }
            
            logger.info(f"📄 Processing PDF: {file_path}")
            loader = PyPDFLoader(file_path)
            documents = loader.load()
            
            if not documents:
                raise ValueError("PDF appears to be empty or unreadable")
            
            logger.info(f"📖 Loaded {len(documents)} pages from PDF")
            
            # Stage 2: Chunking
            yield {
                "stage": "chunking",
                "progress": 30,
                "message": f"Chunking {len(documents)} pages..."
            }
            
            chunks = self.text_splitter.split_documents(documents)
            logger.info(f"✂️  Split into {len(chunks)} chunks")
            
            yield {
                "stage": "chunking",
                "progress": 60,
                "message": f"Created {len(chunks)} chunks"
            }
            
            # Add metadata to chunks
            base_metadata = metadata or {}
            for i, chunk in enumerate(chunks):
                chunk.metadata.update({
                    **base_metadata,
                    "chunk_index": i,
                    "source_type": "pdf",
                    "source": Path(file_path).name,
                })
                # Add user_id to metadata for filtering (backup to namespace)
                if user_id:
                    chunk.metadata["user_id"] = user_id
                # Add PDF ID if provided in metadata (for deletion)
                if "pdf_id" in base_metadata:
                    chunk.metadata["pdf_id"] = base_metadata["pdf_id"]
                if "page" not in chunk.metadata:
                    chunk.metadata["page"] = None
            
            # Stage 3: Embedding & Storing (in batches for progress updates)
            batch_size = 100  # Process in batches of 100
            total_batches = (len(chunks) + batch_size - 1) // batch_size
            all_ids = []
            
            yield {
                "stage": "embedding",
                "progress": 70,
                "message": f"Embedding {len(chunks)} chunks in {total_batches} batches..."
            }
            
            # Process in batches with progress updates
            for i in range(0, len(chunks), batch_size):
                batch = chunks[i:i + batch_size]
                batch_num = (i // batch_size) + 1
                
                # Calculate progress: 70-95% for embedding/storing
                batch_progress = 70 + int((batch_num / total_batches) * 25)
                
                yield {
                    "stage": "embedding",
                    "progress": batch_progress,
                    "message": f"Processing batch {batch_num}/{total_batches} ({len(batch)} chunks)..."
                }
                
                # Add batch to Pinecone with user-specific namespace (this does embedding + storing)
                batch_ids = pinecone_store.add_documents(batch, user_id=user_id)
                all_ids.extend(batch_ids)
                
                yield {
                    "stage": "storing",
                    "progress": batch_progress,
                    "message": f"Stored batch {batch_num}/{total_batches} ({len(batch_ids)} vectors)"
                }
            
            ids = all_ids
            
            # Final result
            result = {
                "status": "success",
                "pages": len(documents),
                "chunks": len(chunks),
                "document_ids": ids,
            }
            
            logger.info(f"✅ PDF processed successfully: {len(chunks)} chunks embedded")
            
            yield {
                "stage": "ready",
                "progress": 100,
                "message": f"Successfully indexed {len(chunks)} chunks",
                "result": result
            }
            
        except Exception as e:
            logger.error(f"❌ Error processing PDF: {e}", exc_info=True)
            yield {
                "stage": "error",
                "progress": 0,
                "message": f"Error: {str(e)}"
            }
    
    async def process_pdf(self, file_path: str, metadata: Optional[dict] = None) -> dict:
        """
        Process a PDF file: load, chunk, and embed into Pinecone.
        
        Args:
            file_path: Path to the PDF file
            metadata: Optional metadata to add to chunks
            
        Returns:
            dict with processing results
        """
        try:
            logger.info(f"📄 Processing PDF: {file_path}")
            
            # Load PDF
            loader = PyPDFLoader(file_path)
            documents = loader.load()
            
            if not documents:
                raise ValueError("PDF appears to be empty or unreadable")
            
            logger.info(f"📖 Loaded {len(documents)} pages from PDF")
            
            # Split into chunks
            chunks = self.text_splitter.split_documents(documents)
            logger.info(f"✂️  Split into {len(chunks)} chunks")
            
            # Add metadata to chunks
            base_metadata = metadata or {}
            for i, chunk in enumerate(chunks):
                chunk.metadata.update({
                    **base_metadata,
                    "chunk_index": i,
                    "source_type": "pdf",
                    "source": Path(file_path).name,
                })
                # Add PDF ID if provided in metadata (for deletion)
                if "pdf_id" in base_metadata:
                    chunk.metadata["pdf_id"] = base_metadata["pdf_id"]
                # Preserve page number if available
                if "page" not in chunk.metadata:
                    chunk.metadata["page"] = None
            
            # Add to Pinecone
            ids = pinecone_store.add_documents(chunks)
            
            result = {
                "status": "success",
                "pages": len(documents),
                "chunks": len(chunks),
                "document_ids": ids,
            }
            
            logger.info(f"✅ PDF processed successfully: {len(chunks)} chunks embedded")
            return result
            
        except Exception as e:
            logger.error(f"❌ Error processing PDF: {e}", exc_info=True)
            raise


# Global instance
pdf_processor = PDFProcessor()

