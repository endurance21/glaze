"""Pinecone vector store service - clean implementation for Pinecone 8.0.0+."""
from typing import List, Optional
from pinecone import Pinecone
from langchain_ollama import OllamaEmbeddings
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_community.vectorstores import Pinecone as LangchainPinecone
from langchain_core.documents import Document

from app.config import settings
from app.core.logger import setup_logger

logger = setup_logger(__name__)


class PineconeStore:
    """Clean Pinecone vector store service for Pinecone 8.0.0+."""
    
    def __init__(self):
        self._client: Optional[Pinecone] = None
        self._index = None
        self._embeddings: Optional[OllamaEmbeddings] = None
        self._vector_store: Optional[LangchainPinecone] = None
        self._initialized = False
    
    def _initialize(self) -> None:
        """Initialize Pinecone connection."""
        if self._initialized:
            return
        
        try:
            logger.info("🔌 Initializing Pinecone connection...")
            
            # Create Pinecone client (v8.0.0+)
            print(settings.pinecone_api_key)
            self._client = Pinecone(api_key=settings.pinecone_api_key)
            logger.info("✅ Pinecone client created")
            # print(self._client.list_indexes())
            # Get index - use host if provided (for serverless)
            index_name = settings.pinecone_index_name
            if settings.pinecone_host:
                host = settings.pinecone_host.replace("https://", "").replace("http://", "")
                logger.info(f"📡 Connecting to index '{index_name}' with host: {host}")
                self._index = self._client.Index(index_name, host=host)
            else:
                logger.info(f"📡 Connecting to index '{index_name}' (auto-discover)")
                self._index = self._client.Index(index_name)
            
            logger.info(f"✅ Connected to index: {index_name}")
            
            # Initialize embeddings
            # Use sentence-transformers for 384-dim embeddings (matches Pinecone index)
            # The index expects 384 dimensions, so we use all-MiniLM-L6-v2
            try:
                self._embeddings = HuggingFaceEmbeddings(
                    model_name="sentence-transformers/all-MiniLM-L6-v2"
                )
                logger.info(f"✅ Embeddings initialized: all-MiniLM-L6-v2 (384 dimensions)")
            except Exception as e:
                logger.warning(f"Failed to load HuggingFace embeddings, trying Ollama: {e}")
                # Fallback to Ollama if sentence-transformers fails
                self._embeddings = OllamaEmbeddings(
                    model=settings.ollama_embedding_model,
                    base_url=settings.ollama_base_url
                )
                logger.info(f"✅ Embeddings initialized: {settings.ollama_embedding_model}")
            
            # Workaround: Monkey patch for langchain_community compatibility
            # The wrapper checks isinstance(index, pinecone.Index) but Index isn't directly importable in v8.0.0
            import pinecone as pinecone_module
            IndexClass = type(self._index)
            if not hasattr(pinecone_module, 'Index'):
                pinecone_module.Index = IndexClass
            
            # Initialize LangChain vector store wrapper
            init_kwargs = {
                "index": self._index,
                "embedding": self._embeddings,
                "text_key": "text",
            }
            if settings.pinecone_namespace:
                init_kwargs["namespace"] = settings.pinecone_namespace
                logger.info(f"📦 Using namespace: {settings.pinecone_namespace}")
            
            self._vector_store = LangchainPinecone(**init_kwargs)
            
            self._initialized = True
            logger.info("✅ Vector store initialized successfully")
            
        except Exception as e:
            logger.error(f"❌ Failed to initialize Pinecone: {e}", exc_info=True)
            raise
    
    def add_documents(self, documents: List[Document], user_id: Optional[str] = None, namespace: Optional[str] = None) -> List[str]:
        """Add documents to Pinecone with user-specific namespace."""
        if not documents:
            return []
        
        self._initialize()
        
        # Use user_id as namespace for per-user isolation
        # If user_id is provided, use it as namespace; otherwise use default namespace
        if user_id:
            namespace = f"user_{user_id}"
            logger.info(f"📤 Adding {len(documents)} documents to user namespace: {namespace}")
        else:
            namespace = namespace or settings.pinecone_namespace
            logger.info(f"📤 Adding {len(documents)} documents to namespace: {namespace}")
        
        try:
            ids = self._vector_store.add_documents(documents, namespace=namespace)
            logger.info(f"✅ Successfully added {len(ids)} documents to namespace: {namespace}")
            return ids
        except Exception as e:
            logger.error(f"❌ Error adding documents: {e}", exc_info=True)
            raise
    
    @property
    def embeddings(self):
        """Get embeddings instance."""
        self._initialize()
        return self._embeddings
    
    def search(self, query: str, user_id: Optional[str] = None, k: int = 5, namespace: Optional[str] = None) -> List[Document]:
        """Search for similar documents in user-specific namespace."""
        self._initialize()
        
        # Use user_id as namespace for per-user isolation
        # If user_id is provided, use it as namespace; otherwise use default namespace
        if user_id:
            namespace = f"user_{user_id}"
            logger.info(f"🔍 Searching in user namespace: {namespace}")
        else:
            namespace = namespace or settings.pinecone_namespace
            logger.info(f"🔍 Searching in namespace: {namespace}")
        
        try:
            results = self._vector_store.similarity_search(
                query=query,
                k=k,
                namespace=namespace
            )
            logger.info(f"🔍 Found {len(results)} results for query in namespace: {namespace}")
            return results
        except Exception as e:
            logger.error(f"❌ Search error: {e}", exc_info=True)
            raise
    
    def delete_by_user(self, user_id: str) -> None:
        """Delete all documents for a user by deleting their namespace."""
        self._initialize()
        namespace = f"user_{user_id}"
        
        try:
            # Delete all vectors in the user's namespace using metadata filter
            logger.info(f"🗑️  Deleting all documents for user: {user_id} (namespace: {namespace})")
            
            # Use delete with metadata filter to delete all vectors for this user
            self._index.delete(
                filter={"user_id": user_id},
                namespace=namespace
            )
            logger.info(f"✅ Deleted all documents for user: {user_id}")
        except Exception as e:
            logger.error(f"❌ Error deleting user documents: {e}", exc_info=True)
            raise
    
    def delete_by_pdf_id(self, pdf_id: str, user_id: Optional[str] = None) -> None:
        """Delete all vectors for a specific PDF ID."""
        self._initialize()
        
        namespace = f"user_{user_id}" if user_id else settings.pinecone_namespace
        
        try:
            logger.info(f"🗑️  Deleting vectors for PDF ID: {pdf_id} (namespace: {namespace})")
            
            # Delete vectors matching the PDF ID
            # The pdf_id is stored in metadata as "pdf_id" field
            self._index.delete(
                filter={"pdf_id": pdf_id},
                namespace=namespace
            )
            logger.info(f"✅ Deleted vectors for PDF ID: {pdf_id}")
        except Exception as e:
            logger.error(f"❌ Error deleting vectors for PDF ID {pdf_id}: {e}", exc_info=True)
            raise
    
    def get_all_documents(self, user_id: Optional[str] = None, limit: int = 1000) -> List[Document]:
        """Get all documents from user's namespace for summarization.
        Uses a generic query to retrieve diverse documents."""
        self._initialize()
        
        namespace = f"user_{user_id}" if user_id else settings.pinecone_namespace
        logger.info(f"📚 Getting all documents from namespace: {namespace}")
        
        try:
            # Use a generic query to get diverse documents
            # We'll query with common words to get a variety of documents
            results = self._vector_store.similarity_search(
                query="document information content data",
                k=min(limit, 100),  # Pinecone typically limits to 100 per query
                namespace=namespace
            )
            
            # If we need more, we can do multiple queries with different terms
            if limit > 100:
                additional_queries = ["summary overview details", "text content information"]
                for query_term in additional_queries:
                    more_results = self._vector_store.similarity_search(
                        query=query_term,
                        k=100,
                        namespace=namespace
                    )
                    # Add unique documents (by content hash)
                    seen_content = {doc.page_content[:100] for doc in results}
                    for doc in more_results:
                        if doc.page_content[:100] not in seen_content:
                            results.append(doc)
                            seen_content.add(doc.page_content[:100])
                            if len(results) >= limit:
                                break
                    if len(results) >= limit:
                        break
            
            logger.info(f"📚 Retrieved {len(results)} documents from namespace: {namespace}")
            return results[:limit]
        except Exception as e:
            logger.error(f"❌ Error getting all documents: {e}", exc_info=True)
            return []


# Global instance
pinecone_store = PineconeStore()
