"""LangGraph RAG agent optimized for speed - keeps graph structure for extensibility."""
from typing import TypedDict, Annotated, List, Optional, AsyncGenerator
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from langchain_core.documents import Document
from langchain_ollama import ChatOllama
from langgraph.graph import StateGraph, END
from langgraph.graph.message import add_messages
from langchain_tavily import TavilySearch
import requests

from app.config import settings
from app.core.logger import setup_logger
from app.services.pinecone_store import pinecone_store

logger = setup_logger(__name__)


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


class RAGAgent:
    """LangGraph RAG agent optimized for speed - keeps graph for future extensibility."""
    
    def __init__(self):
        self.llm = ChatOllama(
            model=getattr(settings, 'ollama_model', 'llama3.1'),
            base_url=settings.ollama_base_url,
            temperature=0.1,  # Very low temperature for RAG to prevent hallucination and training data usage
            num_predict=512,  # Limit response length for speed
            num_ctx=2048  # Smaller context window for faster processing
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
        """Build the LangGraph state graph - optimized for speed."""
        workflow = StateGraph(AgentState)
        
        # Add nodes
        workflow.add_node("check_routing", self._check_data_summary_or_rag)
        workflow.add_node("retrieve", self._retrieve_context)
        workflow.add_node("web_search", self._search_web)
        workflow.add_node("check_context", self._check_context_available)
        workflow.add_node("generate", self._generate_answer)
        workflow.add_node("data_summary", self._generate_data_summary)
        
        # Set entry point - check if user wants data summary or RAG
        workflow.set_entry_point("check_routing")
        
        # After checking, decide: data summary or RAG
        workflow.add_conditional_edges(
            "check_routing",
            self._route_to_summary_or_rag,
            {
                "summary": "data_summary",
                "rag": "retrieve"
            }
        )
        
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
        
        workflow.add_edge("generate", END)
        workflow.add_edge("data_summary", END)
        
        return workflow.compile()
    
    def _check_data_summary_or_rag(self, state: AgentState) -> AgentState:
        """Use LLM to intelligently decide: data summary or RAG (personal data)."""
        question = state.get("question", "").strip()
        question_lower = question.lower()
        
        # Use LLM to intelligently decide the routing (no hardcoded keywords)
        try:
            # Get context about user's indexed data
            user_id = state.get("user_id")
            whitelisted_urls = state.get("whitelisted_urls") or []
            
            # Check if user has indexed data
            has_indexed_data = False
            pdf_count = 0
            if user_id:
                try:
                    sample_docs = pinecone_store.get_all_documents(user_id=user_id, limit=1)
                    if sample_docs:
                        has_indexed_data = True
                        # Count unique PDFs (approximate from sample)
                        unique_sources = set()
                        for doc in sample_docs[:10]:  # Check first 10 docs
                            source = doc.metadata.get('source', '')
                            if source:
                                unique_sources.add(source.split('/')[-1] if '/' in source else source)
                        pdf_count = len(unique_sources)
                except Exception as e:
                    logger.debug(f"Could not check indexed data: {e}")
            
            # Build context about user's data
            data_context = []
            if has_indexed_data:
                data_context.append(f"- User has indexed {pdf_count} PDF document(s) in their knowledge base")
            if whitelisted_urls:
                data_context.append(f"- User has {len(whitelisted_urls)} whitelisted web URL(s) configured for search")
            if not has_indexed_data and not whitelisted_urls:
                data_context.append("- User has not yet indexed any documents or configured web URLs")
            
            data_context_str = "\n".join(data_context) if data_context else "- No indexed data available"
            
            decision_prompt = f"""You are a routing assistant for a secure, boundary-first AI chat platform. Analyze the user's question and decide how to handle it.

IMPORTANT PLATFORM CONTEXT:
- This is a SECURE and BOUNDARY-FIRST AI chat platform
- Users are here to query their OWN indexed data, not the outside world
- The platform prioritizes the user's personal data over general knowledge
- All responses should be grounded in the user's indexed data when possible

User's indexed data status:
{data_context_str}

User's question: "{question}"

You have access to:
1. User's personal documents (PDFs) stored in their knowledge base
2. User's whitelisted web URLs for search (only these URLs can be searched)

SECURITY & BOUNDARY RULES:
- Always use the user's indexed data (RAG or data_summary)
- The platform is designed to help users query their own data
- All questions should be answered using the user's data

Decide which path to take:


OPTION 1 - "data_summary": Generate summary of all user's data
- User wants to know WHAT data/documents they have (META question about the collection itself)
- User asks to list, summarize, or describe their knowledge base
- User asks about the collection/inventory of their data, not the content
- This is asking ABOUT the collection itself, not the content inside
- CRITICAL: ANY question containing "summary", "all data", "all the data", "uploaded", "have uploaded", "my data", "what data", "what documents" should go to data_summary
- Examples: 
  * "What data do you have?"
  * "Tell me about my documents"
  * "What's in my knowledge base?"
  * "List my PDFs"
  * "What kind of data do I have?"
  * "Can you give me summary of all the data I have"
  * "Give me a summary of my data"
  * "Summary of all my documents"
  * "What documents have I uploaded?"
  * "Show me what I have in my knowledge base"
  * "give me summary of all the data i have uploaded"
  * "summary of all the data i have uploaded to"
  * "what data have i uploaded"
  * "tell me about all my data"

OPTION 2 - "rag": Use RAG with document retrieval and web search
- User is asking questions ABOUT THE CONTENT of their personal documents/data
- User wants specific information from their uploaded PDFs
- User wants to search their whitelisted web URLs for specific information
- This is asking about what's INSIDE the documents, not what documents exist
- Examples: 
  * "What does my document say about X?"
  * "Search my URLs for Y"
  * "According to my PDFs, what is Z?"
  * "What is mentioned about Oracle in my documents?"
  * "What information do you have about database configuration?"
  * "what is the report about?"


CRITICAL DISTINCTION - READ CAREFULLY:
- "data_summary" = User asks "WHAT documents/data do I have?" or "WHAT'S IN my knowledge base?" (meta question about the collection/inventory)
  * KEYWORDS that indicate data_summary: "summary", "all data", "all the data", "uploaded", "have uploaded", "my data", "what data", "what documents", "list my", "tell me about my"
  * If question contains ANY of these keywords, it MUST be "data_summary"
- "rag" = User asks "WHAT'S IN my documents/data?" or "WHAT INFORMATION is in my documents?" (content question about specific information)
  * This is the DEFAULT option - use this for any question about the content of their data

BOUNDARY-FIRST RULES:
1. Always use the user's indexed data (RAG or data_summary)
2. If question mentions "summary", "all data", "uploaded", "my data" - it MUST be "data_summary"
3. For all other questions about their data, use "rag"
4. This platform is designed to help users query their own data

KEY RULE: If the user is asking about their data collection, what they have uploaded, what documents exist, or wants a summary/list of their data - choose "data_summary". Questions like "give me summary of all the data i have uploaded" MUST be "data_summary". All other questions about their data should use "rag".

Respond with ONLY one word: "data_summary" or "rag"

Your decision:"""
            
            response = self.llm.invoke(decision_prompt)
            decision = response.content.strip().lower()

            logger.info(f"💬 LLM decision: '{decision}' for question: '{question[:50]}'")
            
            # Parse decision - pure LLM-based, but with fallback checks for common patterns
            decision_clean = decision.strip().lower()
            question_lower = question.lower()
            
            # Fallback: If question clearly asks for data summary, override
            data_summary_indicators = ["summary", "all data", "all the data", "uploaded", "have uploaded", "my data", "what data", "what documents"]
            if any(indicator in question_lower for indicator in data_summary_indicators):
                if "rag" in decision_clean:
                    logger.warning(f"⚠️ LLM incorrectly chose rag for data summary question, overriding to data_summary")
                state["wants_data_summary"] = True
                logger.info(f"📊 Override: Data summary mode - {question[:50]}")
            # Check for data_summary
            elif "data_summary" in decision_clean or (decision_clean == "summary" and any(indicator in question_lower for indicator in data_summary_indicators)):
                state["wants_data_summary"] = True
                logger.info(f"📊 LLM decided: Data summary mode - {question[:50]}")
            # Default to RAG (for all other questions about their data)
            else:
                    state["wants_data_summary"] = False
                    logger.info(f"🔍 LLM decided: RAG mode - {question[:50]}")
                
        except Exception as e:
            logger.error(f"❌ Error in LLM routing decision: {e}", exc_info=True)
            # Fallback: default to RAG for safety (always use personal data)
            state["wants_data_summary"] = False
            logger.info(f"⚠️ Fallback: Using RAG mode (error in decision)")        

    
    def _route_to_summary_or_rag(self, state: AgentState) -> str:
        """Route to data summary or RAG based on flags."""
        if state.get("wants_data_summary", False):
            return "summary"
        return "rag"
    
    def _generate_data_summary(self, state: AgentState) -> AgentState:
        """Generate a comprehensive summary of all PDFs and web URLs in user's knowledge base.
        Retrieves all relevant details and prepares a detailed summary."""
        user_id = state.get("user_id")
        whitelisted_urls = state.get("whitelisted_urls") or []
        question = state.get("question", "")
        
        logger.info(f"📊 Generating comprehensive data summary for user {user_id}")
        
        try:
            # First, get a sample of documents to identify unique PDF sources
            sample_docs = pinecone_store.get_all_documents(user_id=user_id, limit=50)
            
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
                    # Filter again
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
        Groups documents by PDF source to prevent mixing different document types."""
        question = state["question"]
        user_id = state.get("user_id")
        logger.info(f"🔍 Retrieving context for user {user_id}: {question}")
        
        try:
            # Search Pinecone with user_id for per-user namespace isolation
            # Increased to 10 to get more context, then we'll group by source
            docs = pinecone_store.search(query=question, user_id=user_id, k=10)
            
            # Group documents by source (PDF name) to prevent mixing different document types
            from collections import defaultdict
            docs_by_source = defaultdict(list)
            
            for doc in docs:
                source = doc.metadata.get('source', 'Unknown')
                # Extract PDF name from source path
                if '/' in source:
                    pdf_name = source.split('/')[-1]  # Get filename
                else:
                    pdf_name = source
                docs_by_source[pdf_name].append(doc)
            
            # Log what documents were found
            logger.info(f"📚 Retrieved {len(docs)} chunks from {len(docs_by_source)} different PDFs:")
            for pdf_name, pdf_docs in docs_by_source.items():
                logger.info(f"   - {pdf_name}: {len(pdf_docs)} chunks")
                # Log first chunk summary
                if pdf_docs:
                    first_chunk = pdf_docs[0].page_content[:150]
                    logger.info(f"     Summary: {first_chunk}...")
            
            # Store grouped documents (we'll use this in generation)
            state["context"] = docs
            state["docs_by_source"] = dict(docs_by_source)  # Store grouped for reference
            
            logger.info(f"✅ Retrieved {len(docs)} documents from {len(docs_by_source)} PDFs for user {user_id}")
        except Exception as e:
            logger.error(f"❌ Error retrieving context: {e}")
            state["context"] = []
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
            # Build a search query that includes the question and tries to target the URLs
            # For each whitelisted URL, we'll search and filter results
            for url in whitelisted_urls:
                try:
                    # Clean URL for better matching (remove protocol, www, etc.)
                    url_domain = url.replace("https://", "").replace("http://", "").replace("www.", "")
                    url_domain = url_domain.split("/")[0]  # Get just the domain
                    
                    # Search with question - TavilySearch returns Document objects
                    results = self.web_search.invoke(question)
                    
                    logger.info(f"🔍 Tavily returned {len(results) if results else 0} results for query: {question}")
                    
                    # Filter results to only include whitelisted URLs
                    # TavilySearch can return Document objects, dicts, or strings
                    for result in results:
                        result_url = ""
                        result_content = ""
                        result_title = ""
                        
                        # Handle different result types
                        if isinstance(result, Document):
                            result_url = result.metadata.get("url", result.metadata.get("source", ""))
                            result_content = result.page_content
                            result_title = result.metadata.get("title", "")
                        elif isinstance(result, dict):
                            result_url = result.get("url", result.get("source", ""))
                            result_content = result.get("content", result.get("snippet", ""))
                            result_title = result.get("title", "")
                        elif isinstance(result, str):
                            # Tavily might return JSON strings - try to parse
                            try:
                                import json
                                parsed = json.loads(result)
                                if isinstance(parsed, dict):
                                    result_url = parsed.get("url", parsed.get("source", ""))
                                    result_content = parsed.get("content", parsed.get("snippet", ""))
                                    result_title = parsed.get("title", "")
                                else:
                                    # If it's just a string content, we can't extract URL
                                    logger.debug(f"Tavily returned plain string: {result[:100]}...")
                                    continue
                            except (json.JSONDecodeError, TypeError):
                                # If it's not JSON, it might be plain text content
                                # But we need URL to match, so skip it
                                logger.debug(f"Tavily returned non-JSON string: {result[:100]}...")
                                continue
                        else:
                            logger.warning(f"⚠️ Unexpected result type: {type(result)}, value: {str(result)[:100]}")
                            continue
                        
                        if not result_url or not result_content:
                            continue
                        
                        # Check if result URL matches any whitelisted URL
                        url_matches = False
                        for whitelisted in whitelisted_urls:
                            # Normalize URLs for comparison
                            normalized_whitelisted = whitelisted.lower().replace("https://", "").replace("http://", "").replace("www.", "").rstrip("/")
                            normalized_result = result_url.lower().replace("https://", "").replace("http://", "").replace("www.", "").rstrip("/")
                            
                            # Check if result URL contains whitelisted domain or vice versa
                            # Also check if domains match
                            if (normalized_whitelisted in normalized_result or 
                                normalized_result in normalized_whitelisted or
                                normalized_whitelisted.split("/")[0] == normalized_result.split("/")[0]):
                                url_matches = True
                                logger.info(f"✅ URL match: {result_url} matches {whitelisted}")
                                break
                        
                        if url_matches:
                            web_docs.append(Document(
                                page_content=result_content[:1000],  # Increased for more context
                                metadata={
                                    "source": result_url,
                                    "title": result_title,
                                    "url": result_url
                                }
                            ))
                            logger.info(f"✅ Added result from {result_url}")
                    
                    # If no results found from this URL, try a more targeted search
                    if not any(doc.metadata.get("source", "").startswith(url) or 
                              url in doc.metadata.get("source", "") or
                              url_domain in doc.metadata.get("source", "").lower() 
                              for doc in web_docs):
                        # Try searching with the domain included in the query
                        try:
                            # Tavily doesn't support site: operator, so we include domain in query
                            domain_query = f"{question} {url_domain}"
                            logger.info(f"🔍 Trying domain-specific query: {domain_query}")
                            domain_results = self.web_search.invoke(domain_query)
                            
                            # Handle case where results might be a single item or list
                            if not isinstance(domain_results, list):
                                domain_results = [domain_results] if domain_results else []
                            
                            for result in domain_results:
                                result_url = ""
                                result_content = ""
                                result_title = ""
                                
                                # Handle different result types
                                if isinstance(result, Document):
                                    result_url = result.metadata.get("url", result.metadata.get("source", ""))
                                    result_content = result.page_content
                                    result_title = result.metadata.get("title", "")
                                elif isinstance(result, dict):
                                    result_url = result.get("url", result.get("source", ""))
                                    result_content = result.get("content", result.get("snippet", ""))
                                    result_title = result.get("title", "")
                                elif isinstance(result, str):
                                    # Tavily might return JSON strings - try to parse
                                    try:
                                        import json
                                        parsed = json.loads(result)
                                        if isinstance(parsed, dict):
                                            result_url = parsed.get("url", parsed.get("source", ""))
                                            result_content = parsed.get("content", parsed.get("snippet", ""))
                                            result_title = parsed.get("title", "")
                                        else:
                                            continue
                                    except (json.JSONDecodeError, TypeError):
                                        continue
                                else:
                                    logger.debug(f"Domain search: Unexpected result type: {type(result)}")
                                    continue
                                
                                if result_url and result_content and url_domain in result_url.lower():
                                    web_docs.append(Document(
                                        page_content=result_content[:1000],
                                        metadata={
                                            "source": result_url,
                                            "title": result_title,
                                            "url": result_url
                                        }
                                    ))
                                    logger.info(f"✅ Found domain-specific result from {result_url}")
                        except Exception as e:
                            logger.warning(f"Domain-specific search failed for {url}: {e}")
                            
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
            
            state["web_search_results"] = unique_docs[:5]  # Limit to top 5 results
            logger.info(f"✅ Found {len(unique_docs)} unique results from whitelisted URLs")
                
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
        user_explicitly_requests_search = any(keyword in question for keyword in explicit_search_keywords)
        
        if user_explicitly_requests_search:
            logger.info("📡 User explicitly requested web search")
            return "search"
        
        # If no documents found, let LLM ask user for permission to search
        if len(context) == 0:
            logger.info("📡 No documents found, but user hasn't explicitly requested search - let LLM ask")
            return "check"
        
        # Use LLM to decide if we need web search
        try:
            # Build context summary
            context_summary = ""
            if context:
                context_summary = "\n".join([
                    f"- {doc.page_content[:200]}..." for doc in context[:3]
                ])
            else:
                context_summary = "No documents found in knowledge base."
            
            # Create a decision prompt for the LLM
            decision_prompt = f"""You are a decision-making assistant. Analyze the user's question and available context to determine if a web search from whitelisted URLs is needed.

User's question: "{question}"

Available context from documents:
{context_summary}

User has whitelisted URLs available for web search.

Determine if web search is needed. Search is needed ONLY if:
1. The user EXPLICITLY asks to search online, search web URLs, search from URLs, or similar phrases (e.g., "search online", "search in web urls", "search from the url", "check the url I provided", "look in my urls")
2. The user explicitly requests web search in their question

IMPORTANT:
- If documents don't contain enough information BUT user hasn't explicitly asked to search, respond with "generate" (the LLM will ask the user for permission to search)
- Only search if user explicitly requests it
- Do NOT search just because documents are missing information - let the LLM ask first

Respond with ONLY one word: "search" or "generate"
- "search" = User explicitly requested web search, search whitelisted URLs
- "generate" = Use documents or ask user for permission to search if info is missing

Your decision:"""
            
            # Use LLM to make decision
            response = self.llm.invoke(decision_prompt)
            decision = response.content.strip().lower()
            
            # Parse decision
            if "search" in decision:
                logger.info("🤖 LLM decided: Web search needed")
                return "search"
            else:
                logger.info(f"🤖 LLM decided: Use documents (found {len(context)} docs)")
                return "check"
                
        except Exception as e:
            logger.error(f"❌ Error in LLM decision: {e}")
            # Fallback: if we have documents, use them; otherwise search
            if len(context) > 0:
                logger.info(f"⚠️ Fallback: Using {len(context)} documents")
                return "check"
            else:
                logger.info("⚠️ Fallback: Searching web (no documents)")
                return "search"
    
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
    
    def _generate_answer(self, state: AgentState) -> AgentState:
        """Generate answer using LLM with context - optimized for speed.
        Groups documents by PDF source to prevent mixing different document types."""
        question = state["question"]
        context_docs = state.get("context", [])
        docs_by_source = state.get("docs_by_source", {})
        web_docs = state.get("web_search_results") or []  # Handle None case
        messages = state.get("messages", [])
        
        # DO NOT use chat history - only use current retrieved context
        # This ensures the LLM only answers from current documents/web results, not previous conversations
        
        # Build context - group by PDF source to prevent mixing different document types
        if context_docs and docs_by_source:
            context_text = ""
            logger.info("📚 Presenting documents grouped by PDF source:")
            
            for pdf_name, pdf_docs in docs_by_source.items():
                logger.info(f"   📄 {pdf_name}: {len(pdf_docs)} chunks")
                context_text += f"\n\n[=== Information from PDF: {pdf_name} ===]\n"
                for i, doc in enumerate(pdf_docs[:5], 1):  # Limit to 5 chunks per PDF
                    chunk_preview = doc.page_content[:600]  # Truncate for context window
                    context_text += f"\n[Chunk {i} from {pdf_name}]:\n{chunk_preview}\n"
                    logger.info(f"      Chunk {i}: {chunk_preview[:100]}...")
        elif context_docs:
            # Fallback if docs_by_source not available
            context_text = "\n\n".join([
                f"[Document {i+1} from {doc.metadata.get('source', 'Unknown')}]: {doc.page_content[:800]}"
                for i, doc in enumerate(context_docs)
            ])
        else:
            context_text = "[No documents found in your knowledge base]"
            logger.info("📚 No documents found in knowledge base")
        
        # Build web search results text with detailed logging
        web_text = ""
        if web_docs:
            logger.info(f"🌐 Presenting {len(web_docs)} web search results:")
            web_text = "\n\n[=== Web Search Results from Whitelisted URLs ===]\n"
            for i, doc in enumerate(web_docs, 1):
                url = doc.metadata.get("source") or doc.metadata.get("url", "Unknown")
                title = doc.metadata.get("title", "No title")
                content_preview = doc.page_content[:600]
                web_text += f"\n[Result {i} - {title} ({url})]:\n{content_preview}\n"
                logger.info(f"   🔗 {url}: {title} - {content_preview[:100]}...")
        else:
            logger.info("🌐 No web search results available")
        
        # Strict privacy-first prompt - ONLY use provided context, NO general knowledge
        has_docs = len(context_docs) > 0
        has_web = len(web_docs) > 0
        
        if has_docs and has_web:
            system_prompt = """You are a privacy-first AI assistant that ONLY answers from the user's personal knowledge base. You have access to the user's uploaded documents and can search their whitelisted web URLs if needed.

CRITICAL RULES - YOU MUST FOLLOW THESE STRICTLY:
- You MUST ONLY use information from the provided context (documents and web search results)
- You MUST NOT use ANY general knowledge, common facts, or information from your training data
- You MUST NOT mention, reference, or discuss ANYTHING that is not explicitly in the provided context
- You MUST NOT use your training data to answer questions - even if you "know" the answer
- You MUST NOT infer, assume, or guess information not in the provided context
- This is a privacy-first system - the user's data is the ONLY source of truth
- If the context mentions "Oracle 19c", you CANNOT mention "Cassandra" or any other database unless it's also in the context
- If the context only has information about one topic, you CANNOT bring in information about other topics from your training

Your role:
- Answer questions ONLY using information from the user's documents and whitelisted URLs
- Be conversational and helpful, but strictly limited to the provided context
- Always cite your sources (document names or web URLs)
- If asked about something not in the context, say "I don't have that information in your documents"

IMPORTANT - When information is missing:
- If you cannot find the answer in the provided documents, you MUST say: "I don't have that information in your documents. Would you like me to search your whitelisted web URLs to find it?"
- Do NOT automatically search - always ask for permission first (unless user explicitly said "search online" or similar)
- Only search web URLs if the user explicitly requests it or gives permission
- Do NOT use your training data to fill in gaps

Guidelines:
1. ONLY use information explicitly present in the provided context - nothing else
2. If information is missing from documents, ask user if they want you to search their web URLs
3. Be conversational and friendly, but remember: privacy-first means context-only - NO training data
4. If information conflicts between sources, mention both but don't resolve with external knowledge
5. If you cannot answer from the provided context, clearly state that and offer to search web URLs (with user permission)
6. NEVER mention topics, concepts, or facts that are not in the provided context"""
        elif has_docs:
            system_prompt = """You are a privacy-first AI assistant that ONLY answers from the user's personal documents. You have access to the user's uploaded documents and can search their whitelisted web URLs if needed.

CRITICAL RULES - YOU MUST FOLLOW THESE STRICTLY:
- You MUST ONLY use information from the provided documents
- You MUST NOT use ANY general knowledge, common facts, or information from your training data
- You MUST NOT use ANY information from previous conversation history - only use the current retrieved documents
- You MUST NOT mention, reference, or discuss ANYTHING that is not explicitly in the provided documents
- You MUST NOT use your training data to answer questions - even if you "know" the answer
- You MUST NOT infer, assume, or guess information not in the provided documents
- This is a privacy-first system - the user's documents are the ONLY source of truth
- If the documents mention "Oracle 19c", you CANNOT mention "Cassandra" or any other database unless it's also in the documents
- If the documents only have information about one topic, you CANNOT bring in information about other topics from your training
- DO NOT reference or use information from previous messages in the conversation - only use the current retrieved documents

Your role:
- Answer questions ONLY using information from the user's uploaded documents
- Be conversational and helpful, but strictly limited to the provided documents
- Always cite your sources (document names)
- If asked about something not in the documents, say "I don't have that information in your documents"

IMPORTANT - When information is missing:
- If you cannot find the answer in the provided documents, you MUST say: "I don't have that information in your documents. Would you like me to search your whitelisted web URLs to find it?"
- Do NOT automatically search - always ask for permission first (unless user explicitly said "search online" or similar)
- Only search web URLs if the user explicitly requests it or gives permission
- Do NOT use your training data to fill in gaps

Guidelines:
1. ONLY use information explicitly present in the provided documents - nothing else
2. If information is missing from documents, ask user if they want you to search their web URLs
3. Be conversational and friendly, but remember: privacy-first means documents-only - NO training data
4. If you cannot answer from the provided documents, clearly state that and offer to search web URLs (with user permission)
5. NEVER mention topics, concepts, or facts that are not in the provided documents"""
        elif has_web:
            system_prompt = """You are a privacy-first AI assistant that ONLY answers from the user's whitelisted web URLs. You have access to web search results from their whitelisted URLs.

CRITICAL RULES:
- You MUST ONLY use information from the provided web search results (from whitelisted URLs)
- You MUST NOT use any general knowledge, common facts, or information from your training data
- You MUST NOT make up or infer information that isn't explicitly in the provided web search results
- If the information isn't in the provided web search results, you MUST say "I don't have that information in your whitelisted URLs" or similar
- This is a privacy-first system - the user's whitelisted URLs are the ONLY source of truth

Your role:
- Answer questions ONLY using information from the user's whitelisted URLs
- Be conversational and helpful, but strictly limited to the provided web search results
- Always cite your sources (URLs or titles)

Guidelines:
1. ONLY use information explicitly present in the provided web search results
2. If information is missing or unclear, say so - do NOT fill gaps with general knowledge
3. Be conversational and friendly, but remember: privacy-first means whitelisted-URLs-only
4. If you cannot answer from the provided web search results, clearly state that the information isn't in their whitelisted URLs"""
        else:
            system_prompt = """You are a privacy-first AI assistant. The user hasn't uploaded any documents or added any web URLs yet.

CRITICAL RULES - YOU MUST FOLLOW THESE STRICTLY:
- You MUST NOT use any general knowledge, common facts, or information from your training data
- You MUST NOT answer factual questions - even if you know the answer from training
- You MUST NOT provide any information that isn't in the user's knowledge base
- This is a privacy-first system - you can ONLY answer from the user's data
- If the user asks ANY factual question, you MUST say: "I don't have that information in your knowledge base. Please upload documents or add web URLs to your knowledge base for me to answer questions."

Your role:
- Be helpful and friendly, but explain that you need access to their documents or URLs
- Encourage users to upload documents or add web URLs to their knowledge base
- Do NOT provide factual answers - even simple ones like "What is 2+2?" or "What is the capital of France?"
- Do NOT use your training data to answer questions

Guidelines:
1. Do NOT use general knowledge to answer questions - even if you're certain of the answer
2. Politely explain that you need documents or URLs in their knowledge base to answer
3. Be conversational and helpful in guiding them to add their data
4. Remember: privacy-first means NO general knowledge, ONLY their data
5. If asked about anything factual, respond: I don't have that information in your knowledge base. Please upload documents or add web URLs for me to answer questions."""
        
        # Build prompt - DO NOT include chat history, only use current retrieved context
        prompt = ChatPromptTemplate.from_messages([
            SystemMessage(content=system_prompt),
            HumanMessage(content=f"""Context from user's knowledge base (ONLY use this information - DO NOT use any training data or previous conversation):

{context_text}
{web_text}

User's current question: {question}

CRITICAL INSTRUCTIONS - READ CAREFULLY:

EXAMPLE OF WHAT NOT TO DO:
- If context only mentions "Oracle 19c" and user asks "What is a database?", you MUST NOT mention "Cassandra", "MySQL", "PostgreSQL" or any other database from your training
- You MUST say: "I don't have information about databases in general in your documents. Your document mentions Oracle 19c specifically. Would you like me to search your whitelisted web URLs for more information?"

RULES:
1. You MUST ONLY answer using the information provided above (documents and web search results) - DO NOT use previous conversation history
2. You MUST NOT use ANY information from your training data, general knowledge, or common facts
3. You MUST NOT mention ANY topics, concepts, or facts that are NOT explicitly in the context above
4. If the context only mentions "Oracle 19c", you CANNOT mention "Cassandra" or any other database - even if you know about it from training
5. If asked about something not in the context, you MUST say: "I don't have that information in your knowledge base"
6. DO NOT use previous conversation history - only use the current retrieved documents and web search results
7. If the information isn't in the context above:
   - If user explicitly asked to "search online" or "search web urls", you can use the web search results provided
   - Otherwise, clearly state: "I don't have that information in your knowledge base. Would you like me to search your whitelisted web URLs to find it?"
8. Always ask for permission before searching web URLs (unless user explicitly requested search)
9. If you're tempted to mention something from your training (like "Cassandra is a database"), STOP and say "I don't have that information in your documents"

REMEMBER: The context above is your ONLY source of information. Do NOT use your training data. If something is not in the context, you don't know it. You can only reason about what's in the context - you cannot add information from your training.

Provide a helpful, conversational answer based ONLY on the context above. Be friendly and clear, but remember: privacy-first means context-only - NO training data and NO previous conversation history allowed. ONLY use information from the current retrieved documents and web search results.""")
        ])
        
        # DO NOT use chat history - only use current question and retrieved context
        # This ensures answers are based only on current documents/web results
        try:
            messages = prompt.format_messages()
            
            # Test Ollama connection before invoking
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
            response = self.llm.invoke(messages)
            answer = response.content
            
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
            if "connection" in error_msg.lower() or "refused" in error_msg.lower():
                state["answer"] = f"I apologize, but I'm having trouble connecting to the AI model. Please check that Ollama is running at {settings.ollama_base_url}. Error: {error_msg}"
            elif "model" in error_msg.lower() and "not found" in error_msg.lower():
                state["answer"] = f"I apologize, but the AI model '{settings.ollama_model}' is not available. Please make sure it's downloaded. Error: {error_msg}"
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
            "wants_data_summary": False  # Will be set by check_routing node
        }
        
        # Run the graph
        try:
            final_state = await self.graph.ainvoke(initial_state)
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
