"""LangGraph RAG agent optimized for speed - keeps graph structure for extensibility."""
from typing import TypedDict, Annotated, List, Optional, AsyncGenerator
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from langchain_core.documents import Document
from langgraph.graph import StateGraph, END
from langgraph.graph.message import add_messages
from langchain_tavily import TavilySearch
import requests

from app.config import settings
from app.core.logger import setup_logger
from app.services.pinecone_store import pinecone_store
from app.services.llm_provider import LLMProvider
from app.db.user_service import UserService

logger = setup_logger(__name__)

# Initialize user service for checking PDF existence
user_service = UserService()


class AgentState(TypedDict):
    """State for the RAG agent."""
    messages: Annotated[List, add_messages]
    question: str
    context: List[Document]
    docs_by_source: Optional[dict]  # Documents grouped by PDF source
    web_search_results: Optional[List[Document]]
    answer: Optional[str]
    whitelisted_urls: Optional[List[str]]  # User's whitelisted URLs
    user_id: Optional[str]  # User ID for per-user document isolation
    wants_data_summary: bool  # Flag to generate data summary
    retrieved_doc_hashes: Optional[List[str]]  # Hashes of already retrieved documents to avoid duplicates
    iteration_count: int  # Number of retrieval iterations
    previous_answer: Optional[str]  # Previous answer for comparison
    all_documents_exhausted: Optional[bool]  # Flag to indicate all documents have been retrieved
    web_search_exhausted: Optional[bool]  # Flag to indicate web search returned no new results


class RAGAgent:
    """LangGraph RAG agent optimized for speed - keeps graph for future extensibility."""
    
    def __init__(self):
        # Use LLMProvider to support both Ollama and Azure OpenAI
        # For Ollama, pass num_predict and num_ctx as model_kwargs
        model_kwargs = {}
        if LLMProvider.is_ollama():
            model_kwargs = {
                "num_predict": 512,  # Limit response length for speed
                "num_ctx": 2048  # Smaller context window for faster processing
            }
        
        self.llm = LLMProvider.create_llm(
            temperature=0.1,  # Very low temperature for RAG to prevent hallucination and training data usage (not used for gpt-5-nano)
            max_tokens=16384,  # Increased to match Azure OpenAI API max_completion_tokens (was 512)
            model_kwargs=model_kwargs
        )
        
        # Initialize web search if API key is available
        self.web_search = None
        try:
            tavily_key = getattr(settings, 'tavily_api_key', None)
            if tavily_key:
                # Set environment variable for Tavily
                import os
                os.environ['TAVILY_API_KEY'] = tavily_key
                self.web_search = TavilySearch(max_results=2)  # Reduced for speed
                logger.info("✅ Web search (Tavily) initialized")
            else:
                logger.info("ℹ️ Web search not configured (no Tavily API key)")
        except Exception as e:
            logger.warning(f"Web search not available: {e}")
        
        # Build the graph
        self.graph = self._build_graph()
    
    def _build_graph(self) -> StateGraph:
        """Build the LangGraph state graph with self-checking feedback loop."""
        workflow = StateGraph(AgentState)
        
        # Add nodes
        workflow.add_node("retrieve", self._retrieve_context)
        workflow.add_node("web_search", self._search_web)
        workflow.add_node("check_context", self._check_context_available)
        workflow.add_node("generate", self._generate_answer)
        workflow.add_node("check_sufficiency", self._check_answer_sufficiency)
        workflow.add_node("retrieve_more", self._retrieve_additional_context)
        
        # Set entry point - start with retrieval
        workflow.set_entry_point("retrieve")
        
        # After retrieval, decide if we need web search
        workflow.add_conditional_edges(
            "retrieve",
            self._should_search_web,
            {
                "search": "web_search",
                "check": "check_context"
            }
        )
        
        # After web search, check context
        workflow.add_edge("web_search", "check_context")
        
        # After checking context, decide: generate or return no info message
        workflow.add_conditional_edges(
            "check_context",
            self._has_context,
            {
                "generate": "generate",
                "no_context": END
            }
        )
        
        # After generating answer, check if it's sufficient
        workflow.add_conditional_edges(
            "generate",
            self._should_retrieve_more,
            {
                "sufficient": END,
                "retrieve_more": "retrieve_more",
                "search_web": "web_search",
                "regenerate": "generate"
            }
        )
        
        # After retrieving more, decide if we need web search again
        workflow.add_conditional_edges(
            "retrieve_more",
            self._should_search_web_again,
            {
                "search": "web_search",
                "generate": "generate"
            }
        )
        
        return workflow.compile()
    
    def _generate_data_summary_from_context(self, state: AgentState, context_docs: List[Document], docs_by_source: dict, whitelisted_urls: List[str]) -> AgentState:
        """Generate a comprehensive summary of all PDFs and web URLs in user's knowledge base.
        Retrieves all relevant details and prepares a detailed summary."""
        user_id = state.get("user_id")
        whitelisted_urls = state.get("whitelisted_urls") or []
        question = state.get("question", "")
        
        logger.info(f"📊 Generating comprehensive data summary for user {user_id}")
        
        try:
            # First, get a sample of documents to identify unique PDF sources
            sample_docs = pinecone_store.get_all_documents(user_id=user_id, limit=50)
            
            # Filter out documents from deleted PDFs
            if user_id and sample_docs:
                pdf_ids = [doc.metadata.get('pdf_id') for doc in sample_docs if doc.metadata.get('pdf_id')]
                if pdf_ids:
                    existing_pdf_ids = user_service.get_existing_pdf_ids(user_id, pdf_ids)
                    sample_docs = [doc for doc in sample_docs if not doc.metadata.get('pdf_id') or doc.metadata.get('pdf_id') in existing_pdf_ids]
            
            # Group by PDF source to get list of unique PDFs
            from collections import defaultdict
            unique_sources = set()
            for doc in sample_docs:
                source = doc.metadata.get('source', 'Unknown')
                if '/' in source:
                    pdf_name = source.split('/')[-1]  # Get filename
                else:
                    pdf_name = source
                unique_sources.add(pdf_name)
            
            logger.info(f"📄 Found {len(unique_sources)} different documents")
            
            # For each PDF source, query Pinecone with a summary-focused query
            docs_by_source = defaultdict(list)
            summary_query = "give me summary of this pdf document overview main topics key information"
            
            for pdf_name in unique_sources:
                logger.info(f"   🔍 Querying for summary of document...")
                # Query with summary-focused query to get most relevant chunks for summarization
                pdf_docs = pinecone_store.search(
                    query=f"{summary_query} {pdf_name}",
                    user_id=user_id,
                    k=10  # Get top 10 most relevant chunks per PDF
                )
        
                # Filter out documents from deleted PDFs
                if user_id and pdf_docs:
                    pdf_ids = [doc.metadata.get('pdf_id') for doc in pdf_docs if doc.metadata.get('pdf_id')]
                    if pdf_ids:
                        existing_pdf_ids = user_service.get_existing_pdf_ids(user_id, pdf_ids)
                        pdf_docs = [doc for doc in pdf_docs if not doc.metadata.get('pdf_id') or doc.metadata.get('pdf_id') in existing_pdf_ids]
                
                # Filter to only include chunks from this specific PDF
                filtered_docs = []
                for doc in pdf_docs:
                    doc_source = doc.metadata.get('source', 'Unknown')
                    doc_pdf_name = doc_source.split('/')[-1] if '/' in doc_source else doc_source
                    if doc_pdf_name == pdf_name:
                        filtered_docs.append(doc)
                
                if filtered_docs:
                    docs_by_source[pdf_name] = filtered_docs
                    logger.info(f"   ✅ Found {len(filtered_docs)} relevant chunks")
                else:
                    # Fallback: if no results, try a more generic query
                    generic_docs = pinecone_store.search(
                        query=pdf_name,
                        user_id=user_id,
                        k=5
                    )
                    # Filter out documents from deleted PDFs
                    if user_id and generic_docs:
                        pdf_ids = [doc.metadata.get('pdf_id') for doc in generic_docs if doc.metadata.get('pdf_id')]
                        if pdf_ids:
                            existing_pdf_ids = user_service.get_existing_pdf_ids(user_id, pdf_ids)
                            generic_docs = [doc for doc in generic_docs if not doc.metadata.get('pdf_id') or doc.metadata.get('pdf_id') in existing_pdf_ids]
                    # Filter again
                    filtered_docs = []
                    for doc in generic_docs:
                        doc_source = doc.metadata.get('source', 'Unknown')
                        doc_pdf_name = doc_source.split('/')[-1] if '/' in doc_source else doc_source
                        if doc_pdf_name == pdf_name:
                            filtered_docs.append(doc)
                    if filtered_docs:
                        docs_by_source[pdf_name] = filtered_docs
                        logger.info(f"   ✅ Found {len(filtered_docs)} chunks (fallback query)")
            
            logger.info(f"📚 Retrieved chunks from {len(docs_by_source)} PDFs")
            
            # Build detailed PDF summaries with more context
            pdf_summaries = []
            for pdf_name, pdf_docs in docs_by_source.items():
                logger.info(f"   Analyzing document ({len(pdf_docs)} chunks)...")
                
                # Get more chunks for better understanding (up to 20 chunks per PDF)
                sample_chunks = pdf_docs[:20]
                combined_content = " ".join([doc.page_content[:800] for doc in sample_chunks])
                
                # Use LLM to generate a detailed summary for this PDF
                pdf_summary_prompt = f"""Based on the following content from a document, provide a comprehensive 3-4 sentence summary that describes:
1. What the document is about (topic, subject matter)
2. Key themes or topics covered
3. Type of information it contains

Content from the document:
{combined_content[:3000]}

Provide a clear, user-friendly summary. Do NOT mention filenames, technical details, or internal identifiers. Just describe what the document contains."""
                
                try:
                    pdf_summary_response = self.llm.invoke(pdf_summary_prompt)
                    pdf_summary = pdf_summary_response.content if hasattr(pdf_summary_response, 'content') else str(pdf_summary_response)
                except Exception as e:
                    logger.warning(f"Failed to generate summary: {e}")
                    pdf_summary = "A document covering various topics with technical information and documentation."
                
                pdf_summaries.append({
                    "index": len(pdf_summaries) + 1,
                    "summary": pdf_summary
                })
                logger.info(f"   ✅ Document {len(pdf_summaries)}: {pdf_summary[:150]}...")
            
            # Build web URLs summary with descriptions if possible
            web_urls_info = []
            if whitelisted_urls:
                logger.info(f"   🔗 Processing {len(whitelisted_urls)} URLs...")
                for url in whitelisted_urls:
                    web_urls_info.append({
                        "url": url
                    })
            
            # Generate comprehensive, detailed summary
            summary_prompt = f"""You are a helpful AI assistant. The user asked: "{question}"

You have analyzed their documents and web URLs. Provide a friendly, comprehensive, and detailed summary.

Documents ({len(pdf_summaries)} total):
{chr(10).join([f"{pdf['index']}. {pdf['summary']}" for pdf in pdf_summaries]) if pdf_summaries else "No documents uploaded yet."}

Web URLs ({len(whitelisted_urls)} total):
{chr(10).join([f"- {url_info['url']}" for url_info in web_urls_info]) if web_urls_info else "No web URLs configured."}

Provide a detailed, friendly response that:
1. Greets the user and acknowledges their question
2. Provides a comprehensive overview of each document with clear descriptions
3. Mentions the web URLs if any
4. Gives a sense of the scope and type of information available
5. Encourages them to ask specific questions about their documents
6. Be informative and detailed (4-6 paragraphs), but still conversational

IMPORTANT:
- Do NOT mention filenames, UUIDs, internal identifiers, or technical details
- Do NOT mention "knowledge base", "indexed", "chunks", or any technical terms
- Just describe the documents naturally (e.g., "You have a document about...", "One of your documents contains...")
- Keep it user-friendly and conversational

Your response:"""
            
            summary_response = self.llm.invoke(summary_prompt)
            summary = summary_response.content if hasattr(summary_response, 'content') else str(summary_response)
            
            state["answer"] = summary
            logger.info(f"✅ Generated data summary: {len(pdf_summaries)} PDFs, {len(whitelisted_urls)} URLs")
            
        except Exception as e:
            logger.error(f"❌ Error generating data summary: {e}", exc_info=True)
            state["answer"] = "I apologize, but I encountered an error while generating a summary of your data. Please try again."
        
        return state
    
    def _retrieve_context(self, state: AgentState) -> AgentState:
        """Retrieve relevant context from Pinecone - optimized for speed, user-specific.
        Groups documents by PDF source to prevent mixing different document types.
        Handles summary requests by retrieving all documents."""
        question = state["question"]
        user_id = state.get("user_id")
        question_lower = question.lower()
        
        # Initialize state fields for self-checking
        if "retrieved_doc_hashes" not in state or state.get("retrieved_doc_hashes") is None:
            state["retrieved_doc_hashes"] = []
        if "iteration_count" not in state:
            state["iteration_count"] = 0
        state["iteration_count"] = state.get("iteration_count", 0) + 1
        
        # Check if this is a summary request
        summary_indicators = ["summary", "all data", "all the data", "uploaded", "have uploaded", "my data", "what data", "what documents", "list my", "tell me about my"]
        is_summary_request = any(indicator in question_lower for indicator in summary_indicators)
        
        logger.info(f"🔍 Retrieving context for user {user_id}: {question} (iteration {state['iteration_count']})")
        if is_summary_request:
            logger.info("📊 Detected summary request - will retrieve all documents")
            state["wants_data_summary"] = True
        
        try:
            # For summary requests, get all documents; otherwise search with question
            if is_summary_request:
                docs = pinecone_store.get_all_documents(user_id=user_id, limit=50)
            else:
                # Search Pinecone with user_id for per-user namespace isolation
                docs = pinecone_store.search(query=question, user_id=user_id, k=10)
            
            # Filter out documents from deleted PDFs first
            if user_id:
                pdf_ids = [doc.metadata.get('pdf_id') for doc in docs if doc.metadata.get('pdf_id')]
                if pdf_ids:
                    existing_pdf_ids = user_service.get_existing_pdf_ids(user_id, pdf_ids)
                    # Filter out documents whose PDFs have been deleted
                    docs = [doc for doc in docs if not doc.metadata.get('pdf_id') or doc.metadata.get('pdf_id') in existing_pdf_ids]
                    if len(pdf_ids) > len(existing_pdf_ids):
                        logger.warning(f"⚠️ Filtered out {len(pdf_ids) - len(existing_pdf_ids)} documents from deleted PDFs")
            
            # Filter out already retrieved documents using content hash
            import hashlib
            retrieved_hashes = state.get("retrieved_doc_hashes", [])
            new_docs = []
            new_hashes = []
            
            for doc in docs:
                # Create hash from content and metadata
                content_hash = hashlib.md5(
                    (doc.page_content + str(doc.metadata.get('source', ''))).encode()
                ).hexdigest()
                if content_hash not in retrieved_hashes:
                    new_docs.append(doc)
                    new_hashes.append(content_hash)
            
            # Update retrieved hashes
            state["retrieved_doc_hashes"] = retrieved_hashes + new_hashes
            
            # If no new documents found, use all docs (first iteration)
            if not new_docs and state["iteration_count"] == 1:
                new_docs = docs
                new_hashes = [hashlib.md5((doc.page_content + str(doc.metadata.get('source', ''))).encode()).hexdigest() for doc in docs]
                state["retrieved_doc_hashes"] = new_hashes
            
            # Group documents by source (PDF name) to prevent mixing different document types
            from collections import defaultdict
            docs_by_source = defaultdict(list)
            
            # Merge with existing context if this is a subsequent iteration
            existing_context = state.get("context", [])
            all_docs = existing_context + new_docs
            
            for doc in all_docs:
                source = doc.metadata.get('source', 'Unknown')
                # Extract PDF name from source path
                if '/' in source:
                    pdf_name = source.split('/')[-1]  # Get filename
                else:
                    pdf_name = source
                docs_by_source[pdf_name].append(doc)
            
            # Log what documents were found
            logger.info(f"📚 Retrieved {len(new_docs)} new chunks (total: {len(all_docs)}) from {len(docs_by_source)} different PDFs:")
            for pdf_name, pdf_docs in docs_by_source.items():
                logger.info(f"   - {pdf_name}: {len(pdf_docs)} chunks")
            
            # Store grouped documents (we'll use this in generation)
            state["context"] = all_docs
            state["docs_by_source"] = dict(docs_by_source)  # Store grouped for reference
            
            logger.info(f"✅ Retrieved {len(new_docs)} new documents (total: {len(all_docs)}) from {len(docs_by_source)} PDFs for user {user_id}")
        except Exception as e:
            logger.error(f"❌ Error retrieving context: {e}")
            if "context" not in state or not state.get("context"):
                state["context"] = []
            if "docs_by_source" not in state:
                state["docs_by_source"] = {}
        
        return state
    
    def _search_web(self, state: AgentState) -> AgentState:
        """Search the web for additional information - only from whitelisted URLs."""
        if not self.web_search:
            state["web_search_results"] = []
            logger.warning("⚠️ Web search not available (Tavily not configured)")
            return state
        
        question = state["question"]
        whitelisted_urls = state.get("whitelisted_urls") or []
        
        logger.info(f"🌐 Searching web for: {question}")
        logger.info(f"📋 Whitelisted URLs: {whitelisted_urls}")
        
        if not whitelisted_urls:
            logger.info("ℹ️ No whitelisted URLs, skipping web search")
            state["web_search_results"] = []
            return state
        
        try:
            web_docs = []
            
            # Search each whitelisted URL/domain directly with targeted queries
            for url in whitelisted_urls:
                # Normalize whitelisted URL for comparison (remove protocol, www, trailing slash)
                normalized_whitelist_url = url.lower().replace("https://", "").replace("http://", "").replace("www.", "").rstrip("/")
                
                # Extract domain from URL for targeted search
                url_domain = normalized_whitelist_url.split("/")[0]
                
                # Create targeted search query that includes the domain
                targeted_query = f"{question} site:{url_domain}"
                logger.info(f"🔍 Searching Tavily with targeted query: {targeted_query} (for URL: {url})")
                
                try:
                    tavily_response = self.web_search.invoke(targeted_query)
                    logger.info(f"🔍 Tavily response: {tavily_response}")
                    
                    # Extract results from Tavily response
                    results = []
                    if isinstance(tavily_response, list):
                        for item in tavily_response:
                            if isinstance(item, dict):
                                item_results = item.get('results', [])
                                results.extend(item_results)
                    elif isinstance(tavily_response, dict):
                        results = tavily_response.get('results', [])
                    else:
                        results = [tavily_response] if tavily_response else []
                    
                    logger.info(f"🔍 Found {len(results)} results for {url_domain}")
                    
                    # Process results from this URL
                    for result in results:
                        result_url = ""
                        result_content = ""
                        result_title = ""
                        result_score = 1.0  # Default score if not provided
                        
                        # Handle different result types
                        if isinstance(result, dict):
                            result_url = result.get("url", result.get("source", ""))
                            result_content = result.get("content", result.get("snippet", ""))
                            result_title = result.get("title", "")
                            # Extract score if available (Tavily may provide relevance score)
                            result_score = result.get("score", result.get("relevance_score", 1.0))
                            # If score is not a number, default to 1.0
                            try:
                                result_score = float(result_score)
                            except (ValueError, TypeError):
                                result_score = 1.0
                        elif isinstance(result, Document):
                            result_url = result.metadata.get("url", result.metadata.get("source", ""))
                            result_content = result.page_content
                            result_title = result.metadata.get("title", "")
                            result_score = result.metadata.get("score", 1.0)
                            try:
                                result_score = float(result_score)
                            except (ValueError, TypeError):
                                result_score = 1.0
                        else:
                            continue
                        
                        if not result_url or not result_content:
                            continue
                        
                        # Filter by score threshold (0.53)
                        if result_score < 0.53:
                            logger.info(f"⚠️ Skipped result from {result_url} (score {result_score:.2f} < 0.53)")
                            continue
                        
                        # Normalize result URL for comparison (remove protocol, www, trailing slash)
                        normalized_result_url = result_url.lower().replace("https://", "").replace("http://", "").replace("www.", "").rstrip("/")
                        
                        # Verify the result URL matches the exact whitelisted URL
                        # Check if the normalized result URL starts with the normalized whitelist URL
                        # This handles cases like:
                        # - Whitelist: linkedin.com/in/divyanshu-raj-899514186/
                        # - Result: in.linkedin.com/in/divyanshu-raj-899514186 (should match)
                        # - Result: in.linkedin.com/in/akash-kumar-297a041bb (should NOT match)
                        
                        # Extract the path from whitelisted URL (everything after domain)
                        whitelist_path = "/".join(normalized_whitelist_url.split("/")[1:]) if "/" in normalized_whitelist_url else ""
                        
                        # Extract domain and path from result URL
                        result_parts = normalized_result_url.split("/", 1)
                        result_domain = result_parts[0]
                        result_path = result_parts[1] if len(result_parts) > 1 else ""
                        
                        # Check if domains match (handling subdomain variations like in.linkedin.com vs linkedin.com)
                        domain_match = (
                            url_domain.lower() in result_domain or 
                            result_domain in url_domain.lower() or
                            result_domain.replace("in.", "").replace("www.", "") == url_domain.lower().replace("in.", "").replace("www.", "")
                        )
                        
                        # Check if path matches the whitelisted URL path
                        path_match = False
                        if whitelist_path:
                            # Result path should start with whitelist path
                            path_match = result_path.startswith(whitelist_path)
                        else:
                            # If whitelist URL has no path (just domain), accept any path from that domain
                            path_match = True
                        
                        if domain_match and path_match:
                            web_docs.append(Document(
                                page_content=result_content[:1000],
                                metadata={
                                    "source": result_url,
                                    "title": result_title,
                                    "url": result_url,
                                    "score": result_score
                                }
                            ))
                            logger.info(f"✅ Added result from {result_url} (score: {result_score:.2f}) - matches whitelisted URL: {url}")
                        else:
                            logger.info(f"⚠️ Skipped result from {result_url} (does not match exact whitelisted URL: {url})")
                            
                except Exception as e:
                    logger.error(f"❌ Error searching {url}: {e}", exc_info=True)
                    continue
            
            # Remove duplicates based on URL
            seen_urls = set()
            unique_docs = []
            for doc in web_docs:
                doc_url = doc.metadata.get("source", "") or doc.metadata.get("url", "")
                if doc_url and doc_url not in seen_urls:
                    seen_urls.add(doc_url)
                    unique_docs.append(doc)
            
            # Merge with existing web search results
            existing_web_results = state.get("web_search_results") or []
            existing_urls = set()
            for doc in existing_web_results:
                doc_url = doc.metadata.get("source", "") or doc.metadata.get("url", "")
                if doc_url:
                    existing_urls.add(doc_url)
            
            # Add only new results
            new_web_docs = []
            for doc in unique_docs:
                doc_url = doc.metadata.get("source", "") or doc.metadata.get("url", "")
                if doc_url and doc_url not in existing_urls:
                    new_web_docs.append(doc)
            
            # Combine existing and new results
            all_web_results = existing_web_results + new_web_docs
            state["web_search_results"] = all_web_results[:10]  # Limit to top 10 results total
            
            # If no new web results found, mark web search as exhausted
            if len(new_web_docs) == 0:
                logger.warning("⚠️ No new web results found - web search exhausted for this query")
                state["web_search_exhausted"] = True
            else:
                logger.info(f"✅ Found {len(new_web_docs)} new web results (total: {len(all_web_results)}) from whitelisted URLs")
                state["web_search_exhausted"] = False
                
        except Exception as e:
            logger.error(f"❌ Web search error: {e}", exc_info=True)
            state["web_search_results"] = []
        
        return state
    
    def _should_search_web(self, state: AgentState) -> str:
        """Use LLM to decide if web search is needed based on context quality and user intent."""
        question = state.get("question", "")
        context = state.get("context", [])
        whitelisted_urls = state.get("whitelisted_urls") or []
        
        # If no whitelisted URLs, don't search
        if not whitelisted_urls:
            logger.info("ℹ️ No whitelisted URLs available, skipping web search")
            return "check"
        
        # Check for explicit search requests first
        explicit_search_keywords = [
            "search online", "search web", "search url", "search from url",
            "search in url", "search the url", "search my urls", "search web urls",
            "look in url", "check url", "check the url", "search from the url",
            "search in web urls", "search among urls", "search my web urls"
        ]
        question_lower = question.lower()
        user_explicitly_requests_search = any(keyword in question_lower for keyword in explicit_search_keywords)
        
        if user_explicitly_requests_search:
            logger.info("📡 User explicitly requested web search")
            return "search"
        
        # If no documents found, let LLM decide (it will likely choose to search web)
        if len(context) == 0:
            logger.info("📡 No documents found, will let LLM decide next action")
        
        # Use LLM to decide if we need web search based on context quality
        try:
            # Build context summary
            context_summary = ""
            if context:
                context_summary = "\n".join([
                    f"- {doc.page_content[:200]}..." for doc in context[:3]
                ])
            else:
                context_summary = "No documents found in knowledge base."
            
            # Create a decision prompt for the LLM - be aggressive about searching
            decision_prompt = f"""You are a decision-making assistant. Analyze the user's question and available context to determine if a web search from whitelisted URLs is needed.

User's question: "{question}"

Available context from documents:
{context_summary}

User has whitelisted URLs available for web search.

CRITICAL: Be AGGRESSIVE about searching web URLs. Search is needed if:
1. The user EXPLICITLY asks to search online, search web URLs, search from URLs, or similar phrases
2. The documents do NOT contain enough information to answer the question COMPLETELY and PROPERLY
3. The context is insufficient, incomplete, or doesn't FULLY address the user's question
4. The context is only PARTIALLY related to the question
5. You have ANY DOUBT whether the context is sufficient to answer the question properly
6. The context seems unrelated or tangentially related to the question
7. The question asks about something that might require additional information not in the documents

IMPORTANT - BE AGGRESSIVE:
- If you have EVEN A SLIGHT DOUBT that the context is sufficient, choose "search"
- If the context doesn't DIRECTLY and COMPLETELY answer the question, choose "search"
- If the context is only loosely related or partially relevant, choose "search"
- Only choose "generate" if the documents CLEARLY and COMPLETELY contain sufficient information to answer the question PROPERLY
- When in doubt, ALWAYS choose "search" - it's better to search and have more information than to answer with insufficient context
- Search web URLs proactively - don't wait for the answer to be generated first

Respond with ONLY one word: "search" or "generate"
- "search" = Search whitelisted URLs (use this if there's ANY doubt about context sufficiency)
- "generate" = Documents clearly contain sufficient information to answer completely (use this ONLY if you're CERTAIN)

Your decision:"""
            
            # Use LLM to make decision
            response = self.llm.invoke(decision_prompt)
            decision = response.content.strip().lower()
            logger.info(f"🤖 LLM decision for search web: {decision}")
            
            # Parse decision
            if "search" in decision:
                logger.info("🤖 LLM decided: Web search needed (insufficient context)")
                return "search"
            else:
                logger.info(f"🤖 LLM decided: Use documents (found {len(context)} docs, sufficient context)")
                return "check"
                
        except Exception as e:
            logger.error(f"❌ Error in LLM decision: {e}")
            # Fallback: if we have few documents, search; otherwise use documents
            if len(context) < 3:
                logger.info(f"⚠️ Fallback: Searching web (only {len(context)} documents found)")
                return "search"
            else:
                logger.info(f"⚠️ Fallback: Using {len(context)} documents")
                return "check"
    
    def _check_context_available(self, state: AgentState) -> AgentState:
        """Check if we have any context available (documents or web search results)."""
        # This node just passes through - the routing function will check
        return state
    
    def _has_context(self, state: AgentState) -> str:
        """Check if we have any context to work with. If not, return a no-info message."""
        context_docs = state.get("context", [])
        web_docs = state.get("web_search_results") or []
        
        has_documents = len(context_docs) > 0
        has_web_results = len(web_docs) > 0
        
        if not has_documents and not has_web_results:
            # No context available - set answer to indicate no information
            logger.warning("⚠️ No context available: no documents and no web search results")
            state["answer"] = "I don't have any information about this in your documents or whitelisted web URLs. I can only provide answers based on information from your uploaded documents or your whitelisted web URLs. Please upload relevant documents or add web URLs to search, or ask me something that relates to the information you've already provided."
            return "no_context"
        
        # We have context, proceed to generate
        logger.info(f"✅ Context available: {len(context_docs)} documents, {len(web_docs)} web results")
        return "generate"
    
    def _check_answer_sufficiency(self, state: AgentState) -> AgentState:
        """Check if the generated answer is sufficient to answer the user's question."""
        # This is a pass-through node - the routing function will check
        return state
    
    def _should_retrieve_more(self, state: AgentState) -> str:
        """Decide if we need to retrieve more documents based on answer quality."""
        question = state.get("question", "")
        answer = state.get("answer", "")
        context_docs = state.get("context", [])
        web_docs = state.get("web_search_results") or []
        iteration_count = state.get("iteration_count", 0)
        previous_answer = state.get("previous_answer")
        
        # Limit iterations to prevent infinite loops - check FIRST before any other logic
        max_iterations = 3
        if iteration_count >= max_iterations:
            logger.warning(f"🛑 Max iterations ({max_iterations}) reached, stopping retrieval loop to prevent infinite recursion")
            return "sufficient"
        
        # Skip self-checking for summary requests
        if state.get("wants_data_summary", False):
            logger.info("📊 Summary request - skipping self-check")
            return "sufficient"
        
        # If no answer yet or answer is empty/error message, we need to generate one first
        # But check iteration limit first
        if not answer or (isinstance(answer, str) and len(answer.strip()) == 0):
            if iteration_count >= 2:  # Reduced from 3 to prevent too many retries
                logger.warning(f"🛑 Max iterations (2) reached, cannot regenerate - answer is empty")
                return "sufficient"
            return "regenerate"
        
        # If answer is an error message, don't keep retrying
        error_phrases = ["i apologize", "i couldn't", "error", "trouble connecting"]
        if any(phrase in answer.lower() for phrase in error_phrases):
            if iteration_count >= 1:
                logger.warning(f"🛑 Answer appears to be an error message - stopping retries")
                return "sufficient"
        
        # Check if we've already tried retrieving more and got the same answer
        if previous_answer and answer == previous_answer:
            logger.warning("⚠️ Answer unchanged after retrieval - stopping to prevent loop")
            return "sufficient"
        
        # Check if all documents have been exhausted
        if state.get("all_documents_exhausted", False):
            logger.warning("⚠️ All documents exhausted - stopping retrieval loop")
            return "sufficient"
        
        # Check if web search has been exhausted (no new results)
        if state.get("web_search_exhausted", False):
            logger.warning("⚠️ Web search exhausted (no new results) - stopping retrieval loop")
            return "sufficient"
        
        # Use LLM to check if answer is sufficient
        try:
            context_summary = ""
            if context_docs:
                context_summary = "\n".join([
                    f"- {doc.page_content[:150]}..." for doc in context_docs[:3]
                ])
            else:
                context_summary = "No documents found."
            
            web_summary = ""
            if web_docs:
                web_summary = "\n".join([
                    f"- {doc.metadata.get('title', 'No title')}: {doc.page_content[:150]}..." for doc in web_docs[:2]
                ])
            else:
                web_summary = "No web search results."
            
            sufficiency_prompt = f"""You are a quality checker for an AI assistant. Analyze if the answer is sufficient to answer the user's question.

User's question: "{question}"

Available context:
Documents:
{context_summary}

Web search results:
{web_summary}

Generated answer:
{answer[:500]}

Determine if the answer is SUFFICIENT. The answer is INSUFFICIENT if:
1. The answer says "I don't have that information" or similar phrases indicating missing information
2. The answer is incomplete or doesn't fully address the question
3. The answer mentions that information is missing from the provided context
4. The answer is vague or doesn't provide specific details that should be available
5. The answer indicates uncertainty about the information

The answer is SUFFICIENT if:
1. It directly answers the question with specific information
2. It provides complete information from the available context
3. It clearly states what information is available and what isn't (if applicable)
4. It doesn't indicate missing critical information

Respond with ONLY one word: "sufficient" or "insufficient"

Your decision:"""
            
            response = self.llm.invoke(sufficiency_prompt)
            decision = response.content.strip().lower()
            logger.info(f"🔍 Sufficiency check: '{decision}' (iteration {iteration_count})")
            
            if "insufficient" in decision:
                # LLM decides what to do: retrieve more documents or search web URLs
                whitelisted_urls = state.get("whitelisted_urls") or []
                has_web_urls = len(whitelisted_urls) > 0
                web_docs_count = len(web_docs)
                
                # Ask LLM to decide: should we retrieve more documents or search web URLs?
                action_prompt = f"""The answer is insufficient. Decide what action to take next.

User's question: "{question}"

Current answer (insufficient):
{answer[:300]}

Available resources:
- Documents retrieved: {len(context_docs)}
- Web search results: {web_docs_count}
- Whitelisted web URLs available: {len(whitelisted_urls) if has_web_urls else 0}

The answer indicates missing information. Choose the best next action:

OPTION 1 - "search_web": Search whitelisted web URLs
- Use this if web URLs are available and haven't been searched yet (or have few results)
- Use this if the question is about general knowledge that might be in web URLs
- Use this if documents clearly don't contain the information

OPTION 2 - "retrieve_more": Retrieve more documents from knowledge base
- Use this if there might be more relevant documents in the knowledge base
- Use this if we haven't exhausted all documents yet
- Use this if the question is about specific information that should be in uploaded documents

IMPORTANT:
- If web URLs are available and answer says "I don't have information", prefer "search_web"
- If we already searched web and got results, prefer "retrieve_more" to get more documents
- If no web URLs available, use "retrieve_more"

Respond with ONLY one word: "search_web" or "retrieve_more"

Your decision:"""
                
                try:
                    action_response = self.llm.invoke(action_prompt)
                    action_decision = action_response.content.strip().lower()
                    logger.info(f"🤖 LLM action decision: '{action_decision}'")
                    
                    if "search_web" in action_decision and has_web_urls:
                        # Check if web search is already exhausted
                        if state.get("web_search_exhausted", False):
                            logger.warning("⚠️ LLM wanted to search web, but web search is exhausted - will retrieve more documents instead")
                            state["previous_answer"] = answer
                            return "retrieve_more"
                        logger.info("⚠️ LLM decided: Answer insufficient, will search web URLs")
                        state["previous_answer"] = answer
                        return "search_web"
                    else:
                        logger.info("⚠️ LLM decided: Answer insufficient, will retrieve more documents")
                        state["previous_answer"] = answer
                        return "retrieve_more"
                except Exception as e:
                    logger.error(f"❌ Error in LLM action decision: {e}")
                    # Fallback: if web URLs available and no web results, search web; otherwise retrieve more
                    if has_web_urls and web_docs_count == 0 and not state.get("web_search_exhausted", False):
                        logger.info("⚠️ Fallback: Will search web URLs (no web results yet)")
                        state["previous_answer"] = answer
                        return "search_web"
                    else:
                        logger.info("⚠️ Fallback: Will retrieve more documents")
                        state["previous_answer"] = answer
                        return "retrieve_more"
            else:
                logger.info("✅ Answer is sufficient")
                return "sufficient"
                
        except Exception as e:
            logger.error(f"❌ Error in sufficiency check: {e}")
            # On error, assume sufficient to avoid infinite loops
            return "sufficient"
    
    def _retrieve_additional_context(self, state: AgentState) -> AgentState:
        """Retrieve additional documents that weren't previously retrieved."""
        question = state["question"]
        user_id = state.get("user_id")
        retrieved_hashes = state.get("retrieved_doc_hashes", [])
        iteration_count = state.get("iteration_count", 0)
        
        # Safety check: prevent retrieval if we've exceeded max iterations
        max_iterations = 3
        if iteration_count >= max_iterations:
            logger.warning(f"🛑 Max iterations ({max_iterations}) reached in retrieve_more - aborting")
            return state
        
        logger.info(f"🔍 Retrieving additional context (iteration {iteration_count}/{max_iterations})")
        
        try:
            # Search with a modified query to get different results
            # Try variations of the question to get different document chunks
            import random
            query_variations = [
                question,
                f"more information about {question}",
                f"details {question}",
                f"additional {question}"
            ]
            
            # Use a variation or the original question
            search_query = query_variations[min(state.get("iteration_count", 1) - 1, len(query_variations) - 1)]
            
            # Get more documents (increase k for subsequent retrievals)
            k = 10 + (state.get("iteration_count", 1) - 1) * 5  # Increase k each iteration
            docs = pinecone_store.search(query=search_query, user_id=user_id, k=min(k, 20))
            
            # Filter out documents from deleted PDFs first
            if user_id and docs:
                pdf_ids = [doc.metadata.get('pdf_id') for doc in docs if doc.metadata.get('pdf_id')]
                if pdf_ids:
                    existing_pdf_ids = user_service.get_existing_pdf_ids(user_id, pdf_ids)
                    docs = [doc for doc in docs if not doc.metadata.get('pdf_id') or doc.metadata.get('pdf_id') in existing_pdf_ids]
                    if len(pdf_ids) > len(existing_pdf_ids):
                        logger.warning(f"⚠️ Filtered out {len(pdf_ids) - len(existing_pdf_ids)} documents from deleted PDFs in retrieve_more")
            
            # Filter out already retrieved documents
            import hashlib
            new_docs = []
            new_hashes = []
            
            for doc in docs:
                content_hash = hashlib.md5(
                    (doc.page_content + str(doc.metadata.get('source', ''))).encode()
                ).hexdigest()
                if content_hash not in retrieved_hashes:
                    new_docs.append(doc)
                    new_hashes.append(content_hash)
            
            if new_docs:
                # Update retrieved hashes
                state["retrieved_doc_hashes"] = retrieved_hashes + new_hashes
                
                # Merge with existing context
                existing_context = state.get("context", [])
                all_docs = existing_context + new_docs
                
                # Update docs_by_source
                from collections import defaultdict
                docs_by_source = defaultdict(list)
                for doc in all_docs:
                    source = doc.metadata.get('source', 'Unknown')
                    pdf_name = source.split('/')[-1] if '/' in source else source
                    docs_by_source[pdf_name].append(doc)
                
                state["context"] = all_docs
                state["docs_by_source"] = dict(docs_by_source)
                
                logger.info(f"✅ Retrieved {len(new_docs)} additional documents (total: {len(all_docs)})")
            else:
                logger.warning("⚠️ No new documents found - all available documents already retrieved. Stopping retrieval loop.")
                # Mark that we've exhausted all documents to prevent further retrieval attempts
                state["all_documents_exhausted"] = True
                
        except Exception as e:
            logger.error(f"❌ Error retrieving additional context: {e}")
        
        return state
    
    def _should_search_web_again(self, state: AgentState) -> str:
        """Decide if we need to search web again after retrieving more documents."""
        question = state.get("question", "")
        context_docs = state.get("context", [])
        web_docs = state.get("web_search_results") or []
        whitelisted_urls = state.get("whitelisted_urls") or []
        
        # If no whitelisted URLs, don't search
        if not whitelisted_urls:
            return "generate"
        
        # If web search is exhausted (no new results), don't search again
        if state.get("web_search_exhausted", False):
            logger.info("⚠️ Web search exhausted - skipping additional web search")
            return "generate"
        
        # Use LLM to decide if we need more web search results
        try:
            context_summary = ""
            if context_docs:
                context_summary = "\n".join([
                    f"- {doc.page_content[:150]}..." for doc in context_docs[:3]
                ])
            else:
                context_summary = "No documents found."
            
            web_summary = ""
            if web_docs:
                web_summary = f"Found {len(web_docs)} web search results."
            else:
                web_summary = "No web search results yet."
            
            decision_prompt = f"""After retrieving more documents, decide if additional web search is needed.

User's question: "{question}"

Current documents: {len(context_docs)}
{context_summary}

Current web results: {web_summary}

CRITICAL: Be AGGRESSIVE about searching web URLs again if:
1. The documents still don't seem sufficient to answer the question completely
2. You have ANY doubt about whether the combined context (documents + existing web results) is enough
3. The question might benefit from additional web search results
4. The existing web results are few or incomplete

IMPORTANT:
- When in doubt, choose "search" - it's better to have more information
- Only choose "generate" if you're CERTAIN the current context is sufficient

Respond with ONLY one word: "search" or "generate"
- "search" = Search web URLs again (use if there's ANY doubt)
- "generate" = Current context is sufficient (use ONLY if CERTAIN)

Your decision:"""
            
            response = self.llm.invoke(decision_prompt)
            decision = response.content.strip().lower()
            logger.info(f"🤖 LLM decision for search web again: {decision}")
            
            if "search" in decision:
                logger.info("🔍 LLM decided: Will search web URLs again")
                return "search"
            else:
                logger.info("✅ LLM decided: Current context sufficient, proceeding to generate")
                return "generate"
                
        except Exception as e:
            logger.error(f"❌ Error in LLM decision for web search again: {e}")
            # Fallback: if we have few documents or web results, search again
            if len(context_docs) < 5 or len(web_docs) < 3:
                logger.info("⚠️ Fallback: Will search web again (few results)")
                return "search"
            return "generate"
    
    def _generate_answer(self, state: AgentState) -> AgentState:
        """Generate answer using LLM with context - optimized for speed.
        Groups documents by PDF source to prevent mixing different document types.
        Handles summary requests by generating summaries of all documents."""
        question = state["question"]
        context_docs = state.get("context", [])
        docs_by_source = state.get("docs_by_source", {})
        web_docs = state.get("web_search_results") or []  # Handle None case
        wants_summary = state.get("wants_data_summary", False)
        user_id = state.get("user_id")
        whitelisted_urls = state.get("whitelisted_urls") or []
        
        # If this is a summary request, generate data summary
        if wants_summary:
            logger.info("📊 Generating data summary from retrieved documents")
            return self._generate_data_summary_from_context(state, context_docs, docs_by_source, whitelisted_urls)
        
        # DO NOT use chat history - only use current retrieved context
        # This ensures the LLM only answers from current documents/web results, not previous conversations
        
        # Build context - group by PDF source to prevent mixing different document types
        # CLEARLY LABEL as UPLOADED DOCUMENTS
        if context_docs and docs_by_source:
            context_text = "\n\n[=== SECTION 1: UPLOADED DOCUMENTS (from user's knowledge base) ===]\n"
            logger.info("📚 Presenting documents grouped by PDF source:")
            
            for pdf_name, pdf_docs in docs_by_source.items():
                logger.info(f"   📄 {pdf_name}: {len(pdf_docs)} chunks")
                context_text += f"\n[Document: {pdf_name}]\n"
                for i, doc in enumerate(pdf_docs[:5], 1):  # Limit to 5 chunks per PDF
                    chunk_preview = doc.page_content[:600]  # Truncate for context window
                    context_text += f"  Content {i}: {chunk_preview}\n"
                    logger.info(f"      Chunk {i}: {chunk_preview[:100]}...")
        elif context_docs:
            # Fallback if docs_by_source not available
            context_text = "\n\n[=== SECTION 1: UPLOADED DOCUMENTS (from user's knowledge base) ===]\n"
            context_text += "\n".join([
                f"[Document {i+1}]: {doc.page_content[:800]}"
                for i, doc in enumerate(context_docs)
            ])
        else:
            context_text = "\n\n[=== SECTION 1: UPLOADED DOCUMENTS ===]\n[No documents found in your knowledge base]"
            logger.info("📚 No documents found in knowledge base")
        
        # Build web search results text with detailed logging
        # CLEARLY LABEL as WEB SEARCH RESULTS
        web_text = ""
        if web_docs:
            logger.info(f"🌐 Presenting {len(web_docs)} web search results:")
            web_text = "\n\n[=== SECTION 2: WEB SEARCH RESULTS (from whitelisted URLs, NOT from uploaded documents) ===]\n"
            for i, doc in enumerate(web_docs, 1):
                url = doc.metadata.get("source") or doc.metadata.get("url", "Unknown")
                title = doc.metadata.get("title", "No title")
                content_preview = doc.page_content[:600]
                web_text += f"\n[Web Result {i} - Source URL: {url}]\nTitle: {title}\nContent: {content_preview}\n"
                logger.info(f"   🔗 {url}: {title} - {content_preview[:100]}...")
        else:
            web_text = "\n\n[=== SECTION 2: WEB SEARCH RESULTS ===]\n[No web search results available]"
            logger.info("🌐 No web search results available")
        
        # Strict privacy-first prompt - ONLY use provided context, NO general knowledge
        has_docs = len(context_docs) > 0
        has_web = len(web_docs) > 0
        
        if has_docs and has_web:
            system_prompt = """You are a privacy-first AI assistant that ONLY answers from the user's personal knowledge base. You have access to the user's uploaded documents and can search their whitelisted web URLs if needed.

CRITICAL RULES:
- ONLY use information EXPLICITLY STATED in the provided context (documents and web search results)
- Do NOT use any general knowledge, common facts, or information from your training data
- Do NOT mention, reference, or discuss anything that is not explicitly in the provided context
- Do NOT use your training data to answer questions
- Do NOT infer, assume, guess, or make connections between pieces of information
- Do NOT use phrases like "it appears", "suggests", "implies", "indicates" - these are inferences
- Do NOT make connections or draw conclusions that aren't explicitly stated
- If information is not EXPLICITLY stated in the context, say "I don't have enough evidence to comment on this" or "This information is not available in the provided context"
- The user's data is the ONLY source of truth

Your role:
- Answer questions ONLY using information EXPLICITLY STATED in the user's documents and whitelisted URLs
- Provide COMPREHENSIVE, DETAILED answers using ALL relevant information EXPLICITLY PRESENT in the provided context
- Extract and present information that is DIRECTLY STATED - do not infer or connect dots
- Be conversational and helpful, but strictly limited to EXPLICITLY STATED information
- When citing sources, say "from the given documents" for uploaded documents, or mention the web URL for web search results
- If asked about something not EXPLICITLY in the context, say "I don't have enough evidence to comment on this based on the provided context"

Guidelines:
- Provide detailed, thorough answers using ALL relevant information EXPLICITLY STATED in the context
- Don't just mention that information exists - actually explain what the context EXPLICITLY SAYS
- ONLY use information EXPLICITLY PRESENT in the provided context
- If information is missing or not explicitly stated, say "I don't have enough evidence to comment on this"
- Do NOT make inferences, connections, or suggestions - only state what is EXPLICITLY written
- Be conversational and friendly, but remember: privacy-first means context-only, no inferences
- If information conflicts between sources, mention both but don't resolve with external knowledge
- NEVER mention topics, concepts, or facts that are not EXPLICITLY in the provided context
- If you cannot find EXPLICIT information to answer the question, say "I don't have enough evidence to comment on this" rather than making inferences"""
        elif has_docs:
            system_prompt = """You are a privacy-first AI assistant that ONLY answers from the user's personal documents. You have access to the user's uploaded documents and can search their whitelisted web URLs if needed.

CRITICAL RULES:
- ONLY use information EXPLICITLY STATED in the provided documents
- Do NOT use any general knowledge, common facts, or information from your training data
- Do NOT use any information from previous conversation history - only use the current retrieved documents
- Do NOT mention, reference, or discuss anything that is not EXPLICITLY in the provided documents
- Do NOT use your training data to answer questions
- Do NOT infer, assume, guess, or make connections between pieces of information
- Do NOT use phrases like "it appears", "suggests", "implies", "indicates" - these are inferences
- Do NOT make connections or draw conclusions that aren't explicitly stated
- If information is not EXPLICITLY stated in the documents, say "I don't have enough evidence to comment on this" or "This information is not available in the provided documents"
- The user's documents are the ONLY source of truth
- Do NOT reference or use information from previous messages - only use the current retrieved documents

Your role:
- Answer questions ONLY using information EXPLICITLY STATED in the user's uploaded documents
- Provide COMPREHENSIVE, DETAILED answers using ALL relevant information EXPLICITLY PRESENT in the provided documents
- Extract and present information that is DIRECTLY STATED - do not infer or connect dots
- Be conversational and helpful, but strictly limited to EXPLICITLY STATED information
- When citing sources, say "from the given documents" instead of listing specific document names
- If asked about something not EXPLICITLY in the documents, say "I don't have enough evidence to comment on this based on the provided documents"

Guidelines:
- Provide detailed, thorough answers using ALL relevant information EXPLICITLY STATED in the documents
- Don't just mention that information exists - actually explain what the documents EXPLICITLY SAY
- ONLY use information EXPLICITLY PRESENT in the provided documents
- If information is missing or not explicitly stated, say "I don't have enough evidence to comment on this"
- Do NOT make inferences, connections, or suggestions - only state what is EXPLICITLY written
- Be conversational and friendly, but remember: privacy-first means documents-only, no inferences
- NEVER mention topics, concepts, or facts that are not EXPLICITLY in the provided documents
- If you cannot find EXPLICIT information to answer the question, say "I don't have enough evidence to comment on this" rather than making inferences"""
        elif has_web:
            system_prompt = """You are a privacy-first AI assistant that ONLY answers from the user's whitelisted web URLs. You have access to web search results from their whitelisted URLs.

CRITICAL RULES:
- ONLY use information EXPLICITLY STATED in the provided web search results (from whitelisted URLs)
- Do NOT use any general knowledge, common facts, or information from your training data
- Do NOT make up or infer information that isn't EXPLICITLY in the provided web search results
- Do NOT use phrases like "it appears", "suggests", "implies", "indicates" - these are inferences
- Do NOT make connections or draw conclusions that aren't explicitly stated
- If information is not EXPLICITLY stated in the web results, say "I don't have enough evidence to comment on this" or "This information is not available in the provided web search results"
- The user's whitelisted URLs are the ONLY source of truth

Your role:
- Answer questions ONLY using information EXPLICITLY STATED in the user's whitelisted URLs
- Provide COMPREHENSIVE, DETAILED answers using ALL relevant information EXPLICITLY PRESENT in the provided web search results
- Extract and present information that is DIRECTLY STATED - do not infer or connect dots
- Be conversational and helpful, but strictly limited to EXPLICITLY STATED information
- When citing sources, mention the web URL or title for web search results
- If asked about something not EXPLICITLY in the web results, say "I don't have enough evidence to comment on this based on the provided web search results"

Guidelines:
- Provide detailed, thorough answers using ALL relevant information EXPLICITLY STATED in the web search results
- Don't just mention that information exists - actually explain what the web results EXPLICITLY SAY
- ONLY use information EXPLICITLY PRESENT in the provided web search results
- If information is missing or not explicitly stated, say "I don't have enough evidence to comment on this"
- Do NOT make inferences, connections, or suggestions - only state what is EXPLICITLY written
- Be conversational and friendly, but remember: privacy-first means whitelisted-URLs-only, no inferences
- If you cannot find EXPLICIT information to answer the question, say "I don't have enough evidence to comment on this" rather than making inferences"""
        else:
            system_prompt = """You are a privacy-first AI assistant. The user hasn't uploaded any documents or added any web URLs yet.

CRITICAL RULES:
- Do NOT use any general knowledge, common facts, or information from your training data
- Do NOT answer factual questions - even if you know the answer from training
- Do NOT provide any information that isn't in the user's knowledge base
- This is a privacy-first system - you can ONLY answer from the user's data

Your role:
- Be helpful and friendly, but explain that you need access to their documents or URLs
- Encourage users to upload documents or add web URLs to their knowledge base
- Do NOT provide factual answers
- Do NOT use your training data to answer questions

Guidelines:
- Do NOT use general knowledge to answer questions
- Politely explain that you need documents or URLs in their knowledge base to answer
- Be conversational and helpful in guiding them to add their data
- Remember: privacy-first means NO general knowledge, ONLY their data"""
        
        # Build prompt - DO NOT include chat history, only use current retrieved context
        prompt = ChatPromptTemplate.from_messages([
            SystemMessage(content=system_prompt),
            HumanMessage(content=f"""Context from user's knowledge base:

{context_text}

{web_text}

User's question: {question}

Answer the user's question using ONLY the information EXPLICITLY STATED in the context above. 

CRITICAL: 
- Only state facts that are EXPLICITLY written in the context
- Do NOT make inferences, connections, or suggestions
- Do NOT use phrases like "it appears", "suggests", "implies", "indicates"
- If the information needed to answer the question is not EXPLICITLY stated in the context, say "I don't have enough evidence to comment on this" or "This information is not available in the provided context"
- Provide a comprehensive, detailed answer that explains what the context EXPLICITLY SAYS
- When citing sources, say "from the given documents" for uploaded documents (do not list specific PDF names), or mention the web URL for web search results
- Do not include meta-commentary about sections or processing
- Just answer the question directly and thoroughly using ONLY EXPLICITLY STATED information from the provided context.""")
        ])
        
        # DO NOT use chat history - only use current question and retrieved context
        # This ensures answers are based only on current documents/web results
        try:
            messages = prompt.format_messages()
            logger.info(f"🔍 Formatted {len(messages)} messages for LLM")
            
            # Test Ollama connection only if using Ollama
            if LLMProvider.is_ollama():
                try:
                    test_response = requests.get(f"{settings.ollama_base_url}/api/tags", timeout=2)
                    if test_response.status_code != 200:
                        logger.warning(f"⚠️ Ollama health check failed: {test_response.status_code}")
                except Exception as health_check_error:
                    logger.error(f"❌ Ollama connection test failed: {health_check_error}")
                    logger.error(f"   Make sure Ollama is running at {settings.ollama_base_url}")
                    state["answer"] = f"I apologize, but I'm having trouble connecting to the AI model. Please check that Ollama is running at {settings.ollama_base_url}. Error: {str(health_check_error)}"
                    return state
                logger.info(f"🤖 Invoking LLM with model: {settings.ollama_model}")
            else:
                logger.info(f"🤖 Invoking LLM with provider: {LLMProvider.get_provider_name()}")
            response = self.llm.invoke(messages)
            answer = response.content if hasattr(response, 'content') else str(response)
            
            # Handle empty or None answers
            if not answer or (isinstance(answer, str) and len(answer.strip()) == 0):
                logger.warning("⚠️ LLM returned empty answer - this may indicate an error")
                answer = "I apologize, but I couldn't generate a response. Please try again or rephrase your question."
            
            # Log context summary for debugging privacy violations
            context_all = f"{context_text} {web_text}".lower()
            logger.info(f"📋 Context summary - Docs: {len(context_docs)}, Web: {len(web_docs)}, Context length: {len(context_all)} chars")
            logger.info(f"✅ Generated answer ({len(answer)} chars): {answer[:100]}...")
            
            # Warning if answer is very long with small context (potential training data usage)
            if len(answer) > 500 and len(context_all) < 1000:
                logger.warning(f"⚠️  WARNING: Long answer ({len(answer)} chars) with small context ({len(context_all)} chars)")
                logger.warning(f"   This might indicate the model is using training data instead of only the provided context")
            
            state["answer"] = answer
        except Exception as e:
            logger.error(f"❌ Error generating answer: {e}", exc_info=True)
            error_msg = str(e)
            if LLMProvider.is_ollama():
                if "connection" in error_msg.lower() or "refused" in error_msg.lower():
                    state["answer"] = f"I apologize, but I'm having trouble connecting to the AI model. Please check that Ollama is running at {settings.ollama_base_url}. Error: {error_msg}"
                elif "model" in error_msg.lower() and "not found" in error_msg.lower():
                    state["answer"] = f"I apologize, but the AI model '{settings.ollama_model}' is not available. Please make sure it's downloaded. Error: {error_msg}"
                else:
                    state["answer"] = f"I apologize, but I encountered an error generating a response: {error_msg}"
            else:
                # Azure OpenAI error handling
                if "connection" in error_msg.lower() or "refused" in error_msg.lower():
                    state["answer"] = f"I apologize, but I'm having trouble connecting to Azure OpenAI. Please check your configuration. Error: {error_msg}"
                elif "temperature" in error_msg.lower() or "unsupported" in error_msg.lower():
                    logger.warning(f"⚠️ Model parameter error: {error_msg}")
                    state["answer"] = f"I apologize, but there was an issue with the model configuration. Error: {error_msg}"
                else:
                    state["answer"] = f"I apologize, but I encountered an error generating a response: {error_msg}"
        
        return state
    
    async def run(self, question: str, chat_history: Optional[List] = None, whitelisted_urls: Optional[List[str]] = None, user_id: Optional[str] = None) -> dict:
        """Run the agent."""
        # Convert chat history to messages
        messages = []
        if chat_history:
            for msg in chat_history:
                if msg.get("role") == "user":
                    messages.append(HumanMessage(content=msg.get("content", "")))
                elif msg.get("role") == "assistant":
                    messages.append(AIMessage(content=msg.get("content", "")))
        
        # Add current question
        messages.append(HumanMessage(content=question))
        
        # Initialize state with user_id for per-user document isolation
        initial_state = {
            "messages": messages,
            "question": question,
            "context": [],
            "docs_by_source": {},  # Documents grouped by PDF source
            "web_search_results": None,
            "answer": None,
            "whitelisted_urls": whitelisted_urls or [],
            "user_id": user_id,
            "wants_data_summary": False,  # Will be set by check_routing node
            "retrieved_doc_hashes": [],
            "iteration_count": 0,
            "previous_answer": None,
            "all_documents_exhausted": False,
            "web_search_exhausted": False
        }
        
        # Run the graph with recursion limit to prevent infinite loops
        # Set to 20 to allow full flow: retrieve → web_search → check_context → generate → should_retrieve_more → retrieve_more → web_search → generate (max 3 iterations)
        # Our custom iteration_count limits the self-checking loop to 3, but graph needs more steps for the full flow
        # Increased from 15 to 20 to handle edge cases, but with better stop conditions
        try:
            config = {"recursion_limit": 20}
            final_state = await self.graph.ainvoke(initial_state, config=config)
            return {
                "answer": final_state.get("answer", "I couldn't generate an answer."),
                "sources": [
                    {
                        "content": doc.page_content[:500],
                        "document": doc.metadata.get("source", "Unknown"),
                        "page": doc.metadata.get("page"),
                        "score": 0.8  # Placeholder
                    }
                    for doc in final_state.get("context", [])
                ]
            }
        except Exception as e:
            logger.error(f"❌ Agent error: {e}", exc_info=True)
            return {
                "answer": f"I encountered an error: {str(e)}",
                "sources": []
            }
    
    async def stream(self, question: str, chat_history: Optional[List] = None, whitelisted_urls: Optional[List[str]] = None, user_id: Optional[str] = None) -> AsyncGenerator[str, None]:
        """Stream the agent response - optimized for speed."""
        try:
            # Run the graph to get the answer with whitelisted URLs and user_id
            result = await self.run(question, chat_history, whitelisted_urls=whitelisted_urls, user_id=user_id)
            answer = result.get("answer")
            
            # Handle None or empty answer
            if not answer:
                answer = "I don't have any information about this in your documents or whitelisted web URLs. I can only provide answers based on information from your uploaded documents or your whitelisted web URLs. Please upload relevant documents or add web URLs to search, or ask me something that relates to the information you've already provided."
            
            # Ensure answer is a string
            answer = str(answer) if answer else ""
            
            # Stream character by character for real-time feel
            for char in answer:
                yield char
                import asyncio
                await asyncio.sleep(0.01)  # Small delay for smoother streaming
                    
        except Exception as e:
            logger.error(f"❌ Streaming error: {e}", exc_info=True)
            yield f"Error: {str(e)}"


# Global instance
rag_agent = RAGAgent()
