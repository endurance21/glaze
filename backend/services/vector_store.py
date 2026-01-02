"""Vector store service with Pinecone integration."""
from typing import List, Optional, Tuple, TYPE_CHECKING
from pinecone import Pinecone
from langchain_community.embeddings import OllamaEmbeddings
from langchain_community.vectorstores import Pinecone as LangchainPinecone
from langchain_core.documents import Document

from core.logging import get_logger
from core.exceptions import VectorStoreError
from config import settings

logger = get_logger(__name__)


class VectorStoreService:
    """Service for managing vector store operations with Pinecone."""
    
    def __init__(self):
        self._pinecone_client: Optional[Pinecone] = None
        self._pinecone_index: Optional["Index"] = None
        self._embeddings: Optional[OllamaEmbeddings] = None
        self._vector_store: Optional[LangchainPinecone] = None
        self._initialized = False
        
    def _initialize(self) -> None:
        """Initialize Pinecone connection and vector store."""
        if self._initialized:
            return
        
        try:
            # Initialize Pinecone client (v8.0.0+ - serverless API)
            logger.info("Initializing Pinecone connection...")
            self._pinecone_client = Pinecone(api_key=settings.pinecone_api_key)
            logger.info("✅ Pinecone client initialized")
            
            # Get or create index - SDK auto-discovers endpoint for serverless
            index_name = settings.pinecone_index_name
            
            # Try to connect to index
            # For serverless indexes, we need either:
            # 1. Explicit host (recommended if DNS issues)
            # 2. Auto-discovery (requires api.pinecone.io to be accessible)
            if settings.pinecone_host:
                # Use explicit host if provided (bypasses API call)
                host = settings.pinecone_host.replace("https://", "").replace("http://", "")
                logger.info(f"Connecting to index '{index_name}' with explicit host: {host}")
                self._pinecone_index = self._pinecone_client.Index(index_name, host=host)
            else:
                # Try auto-discovery (may fail if DNS/network issues)
                logger.info(f"Connecting to index '{index_name}' (endpoint will be auto-discovered)")
                try:
                    self._pinecone_index = self._pinecone_client.Index(index_name)
                except Exception as auto_discover_error:
                    # If auto-discovery fails (often DNS/network issues), provide helpful error
                    error_msg = (
                        f"Failed to auto-discover Pinecone index endpoint: {auto_discover_error}. "
                        f"This usually happens due to network/DNS issues. "
                        f"Please set PINECONE_HOST in your .env file to connect directly. "
                        f"Example: PINECONE_HOST=https://rag-oss-xxxxx.svc.aped-xxxxx.pinecone.io"
                    )
                    logger.error(error_msg)
                    raise VectorStoreError(error_msg)
            
            # Verify connection by checking index stats
            try:
                stats = self._pinecone_index.describe_index_stats()
                logger.info(f"✅ Connected to Pinecone index: {index_name}")
                if hasattr(stats, 'namespaces') and stats.namespaces:
                    logger.debug(f"   Available namespaces: {list(stats.namespaces.keys())}")
            except Exception as verify_error:
                logger.warning(f"Connected to index but couldn't verify stats: {verify_error}")
                logger.info(f"✅ Connected to Pinecone index: {index_name} (verification skipped)")
            
            # Initialize embeddings
            self._embeddings = OllamaEmbeddings(
                model=settings.ollama_embedding_model,
                base_url=settings.ollama_base_url
            )
            logger.info(f"✅ Embeddings initialized: {settings.ollama_embedding_model}")
            
            # Initialize LangChain Pinecone vector store
            # Workaround for Pinecone 8.0.0: The wrapper checks isinstance(index, pinecone.Index)
            # but Index is not directly importable. We'll patch the check.
            import pinecone as pinecone_module
            
            # Get the actual Index class type
            IndexClass = type(self._pinecone_index)
            
            # Monkey patch pinecone module to have Index attribute for isinstance check
            if not hasattr(pinecone_module, 'Index'):
                pinecone_module.Index = IndexClass
            
            # Initialize vector store with index object directly
            init_kwargs = {
                "index": self._pinecone_index,
                "embedding": self._embeddings,
                "text_key": "text",  # Metadata key where document text is stored
            }
            if settings.pinecone_namespace:
                init_kwargs["namespace"] = settings.pinecone_namespace
                logger.info(f"Using namespace: {settings.pinecone_namespace}")
            
            self._vector_store = LangchainPinecone(**init_kwargs)
            
            self._initialized = True
            logger.info("✅ Vector store initialized successfully")
            
        except ImportError as e:
            error_msg = (
                f"Pinecone v8.0.0+ is required but not available: {e}. "
                f"Please install: pip install 'pinecone[grpc]>=8.0.0'"
            )
            logger.error(error_msg)
            raise VectorStoreError(error_msg)
        except Exception as e:
            error_msg = f"Failed to initialize vector store: {str(e)}"
            logger.error(error_msg, exc_info=True)
            raise VectorStoreError(error_msg)
    
    @property
    def embeddings(self) -> OllamaEmbeddings:
        """Get embeddings instance."""
        if not self._embeddings:
            self._initialize()
        return self._embeddings
    
    @property
    def vector_store(self) -> LangchainPinecone:
        """Get vector store instance."""
        if not self._vector_store:
            self._initialize()
        return self._vector_store
    
    @property
    def pinecone_index(self) -> "Index":
        """Get Pinecone index instance."""
        if not self._pinecone_index:
            self._initialize()
        return self._pinecone_index
    
    def add_documents(
        self,
        documents: List[Document],
        namespace: Optional[str] = None
    ) -> List[str]:
        """
        Add documents to the vector store.
        
        Args:
            documents: List of Document objects to add
            namespace: Optional namespace (defaults to settings.pinecone_namespace)
            
        Returns:
            List of document IDs
        """
        if not documents:
            logger.warning("No documents provided to add")
            return []
        
        try:
            self._initialize()
            namespace = namespace or settings.pinecone_namespace
            
            logger.info(f"Adding {len(documents)} documents to vector store (namespace: {namespace})")
            ids = self._vector_store.add_documents(
                documents=documents,
                namespace=namespace
            )
            logger.info(f"✅ Successfully added {len(ids)} documents")
            return ids
        except Exception as e:
            logger.error(f"Error adding documents: {e}", exc_info=True)
            raise VectorStoreError(f"Failed to add documents: {str(e)}")
    
    def similarity_search(
        self,
        query: str,
        k: Optional[int] = None,
        filter: Optional[dict] = None,
        namespace: Optional[str] = None
    ) -> List[Document]:
        """
        Perform similarity search.
        
        Args:
            query: Search query string
            k: Number of results to return (defaults to settings.top_k_retrieval)
            filter: Optional metadata filter
            namespace: Optional namespace (defaults to settings.pinecone_namespace)
            
        Returns:
            List of Document objects
        """
        try:
            self._initialize()
            k = k or settings.top_k_retrieval
            namespace = namespace or settings.pinecone_namespace
            
            results = self._vector_store.similarity_search(
                query=query,
                k=k,
                filter=filter,
                namespace=namespace
            )
            logger.debug(f"Found {len(results)} results for query")
            return results
        except Exception as e:
            logger.error(f"Error in similarity search: {e}", exc_info=True)
            raise VectorStoreError(f"Similarity search failed: {str(e)}")
    
    def similarity_search_with_score(
        self,
        query: str,
        k: Optional[int] = None,
        filter: Optional[dict] = None,
        namespace: Optional[str] = None
    ) -> List[Tuple[Document, float]]:
        """
        Perform similarity search with scores.
        
        Args:
            query: Search query string
            k: Number of results to return (defaults to settings.top_k_retrieval)
            filter: Optional metadata filter
            namespace: Optional namespace (defaults to settings.pinecone_namespace)
            
        Returns:
            List of tuples (Document, score) filtered by similarity_threshold
        """
        try:
            self._initialize()
            k = k or settings.top_k_retrieval
            namespace = namespace or settings.pinecone_namespace
            
            results = self._vector_store.similarity_search_with_score(
                query=query,
                k=k,
                filter=filter,
                namespace=namespace
            )
            
            # Filter by similarity threshold
            filtered_results = [
                (doc, score) for doc, score in results
                if score >= settings.similarity_threshold
            ]
            
            logger.debug(f"Found {len(filtered_results)} results above threshold {settings.similarity_threshold}")
            return filtered_results
        except Exception as e:
            logger.error(f"Error in similarity search with score: {e}", exc_info=True)
            raise VectorStoreError(f"Similarity search failed: {str(e)}")
    
    def get_retriever(self, **kwargs):
        """
        Get a retriever from the vector store.
        
        Args:
            **kwargs: Additional search kwargs
            
        Returns:
            VectorStoreRetriever instance
        """
        try:
            self._initialize()
            search_kwargs = {
                "k": settings.top_k_retrieval,
                **kwargs
            }
            return self._vector_store.as_retriever(search_kwargs=search_kwargs)
        except Exception as e:
            logger.error(f"Error creating retriever: {e}", exc_info=True)
            raise VectorStoreError(f"Failed to create retriever: {str(e)}")
    
    def delete_documents(
        self,
        ids: List[str],
        namespace: Optional[str] = None
    ) -> None:
        """
        Delete documents from the vector store.
        
        Args:
            ids: List of document IDs to delete
            namespace: Optional namespace (defaults to settings.pinecone_namespace)
        """
        if not ids:
            logger.warning("No document IDs provided for deletion")
            return
        
        try:
            self._initialize()
            namespace = namespace or settings.pinecone_namespace
            
            logger.info(f"Deleting {len(ids)} documents from namespace: {namespace}")
            self._pinecone_index.delete(ids=ids, namespace=namespace)
            logger.info(f"✅ Successfully deleted {len(ids)} documents")
        except Exception as e:
            logger.error(f"Error deleting documents: {e}", exc_info=True)
            raise VectorStoreError(f"Failed to delete documents: {str(e)}")


# Global instance
vector_store_service = VectorStoreService()
