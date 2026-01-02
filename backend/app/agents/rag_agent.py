"""LangGraph RAG agent optimized for speed - keeps graph structure for extensibility."""
from typing import TypedDict, Annotated, List, Optional, AsyncGenerator
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from langchain_core.documents import Document
from langchain_ollama import ChatOllama
from langgraph.graph import StateGraph, END
from langgraph.graph.message import add_messages
from langchain_tavily import TavilySearch

from app.config import settings
from app.core.logger import setup_logger
from app.services.pinecone_store import pinecone_store

logger = setup_logger(__name__)


class AgentState(TypedDict):
    """State for the RAG agent."""
    messages: Annotated[List, add_messages]
    question: str
    context: List[Document]
    web_search_results: Optional[List[Document]]
    answer: Optional[str]
    whitelisted_urls: Optional[List[str]]  # User's whitelisted URLs
    user_id: Optional[str]  # User ID for per-user document isolation


class RAGAgent:
    """LangGraph RAG agent optimized for speed - keeps graph for future extensibility."""
    
    def __init__(self):
        self.llm = ChatOllama(
            model=getattr(settings, 'ollama_model', 'llama3.1'),
            base_url=settings.ollama_base_url,
            temperature=0.7,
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
        workflow.add_node("retrieve", self._retrieve_context)
        workflow.add_node("web_search", self._search_web)
        workflow.add_node("generate", self._generate_answer)
        
        # Set entry point
        workflow.set_entry_point("retrieve")
        
        # After retrieval, decide if we need web search
        workflow.add_conditional_edges(
            "retrieve",
            self._should_search_web,
            {
                "search": "web_search",
                "generate": "generate"
            }
        )
        workflow.add_edge("web_search", "generate")
        workflow.add_edge("generate", END)
        
        return workflow.compile()
    
    def _retrieve_context(self, state: AgentState) -> AgentState:
        """Retrieve relevant context from Pinecone - optimized for speed, user-specific."""
        question = state["question"]
        user_id = state.get("user_id")
        logger.info(f"🔍 Retrieving context for user {user_id}: {question}")
        
        try:
            # Search Pinecone with user_id for per-user namespace isolation
            # Reduced to 3 for faster retrieval
            docs = pinecone_store.search(query=question, user_id=user_id, k=3)
            state["context"] = docs
            logger.info(f"✅ Retrieved {len(docs)} documents from Pinecone for user {user_id}")
        except Exception as e:
            logger.error(f"❌ Error retrieving context: {e}")
            state["context"] = []
        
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
            return "generate"
        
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
            return "generate"
        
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
                return "generate"
                
        except Exception as e:
            logger.error(f"❌ Error in LLM decision: {e}")
            # Fallback: if we have documents, use them; otherwise search
            if len(context) > 0:
                logger.info(f"⚠️ Fallback: Using {len(context)} documents")
                return "generate"
            else:
                logger.info("⚠️ Fallback: Searching web (no documents)")
                return "search"
    
    def _generate_answer(self, state: AgentState) -> AgentState:
        """Generate answer using LLM with context - optimized for speed."""
        question = state["question"]
        context_docs = state.get("context", [])
        web_docs = state.get("web_search_results") or []  # Handle None case
        
        # Build context - truncate for speed
        if context_docs:
            context_text = "\n\n".join([
                f"[Document {i+1} from {doc.metadata.get('source', 'Unknown')}]: {doc.page_content[:800]}"
                for i, doc in enumerate(context_docs)
            ])
        else:
            context_text = "[No documents found in your knowledge base]"
        
        web_text = ""
        if web_docs:
            web_text = "\n\n[Web Search Results]:\n" + "\n\n".join([
                f"[Source {i+1} - {doc.metadata.get('title', 'Unknown')} ({doc.metadata.get('source', 'web')})]: {doc.page_content[:600]}"
                for i, doc in enumerate(web_docs)
            ])
        
        # Strict privacy-first prompt - ONLY use provided context, NO general knowledge
        has_docs = len(context_docs) > 0
        has_web = len(web_docs) > 0
        
        if has_docs and has_web:
            system_prompt = """You are a privacy-first AI assistant that ONLY answers from the user's personal knowledge base. You have access to the user's uploaded documents and can search their whitelisted web URLs if needed.

CRITICAL RULES:
- You MUST ONLY use information from the provided context (documents and web search results)
- You MUST NOT use any general knowledge, common facts, or information from your training data
- You MUST NOT make up or infer information that isn't explicitly in the provided context
- This is a privacy-first system - the user's data is the ONLY source of truth

Your role:
- Answer questions ONLY using information from the user's documents and whitelisted URLs
- Be conversational and helpful, but strictly limited to the provided context
- Always cite your sources (document names or web URLs)

IMPORTANT - When information is missing:
- If you cannot find the answer in the provided documents, you MUST ask the user: "I don't have that information in your documents. Would you like me to search your whitelisted web URLs to find it?"
- Do NOT automatically search - always ask for permission first (unless user explicitly said "search online" or similar)
- Only search web URLs if the user explicitly requests it or gives permission

Guidelines:
1. ONLY use information explicitly present in the provided context
2. If information is missing from documents, ask user if they want you to search their web URLs
3. Be conversational and friendly, but remember: privacy-first means context-only
4. If information conflicts between sources, mention both but don't resolve with external knowledge
5. If you cannot answer from the provided context, clearly state that and offer to search web URLs (with user permission)"""
        elif has_docs:
            system_prompt = """You are a privacy-first AI assistant that ONLY answers from the user's personal documents. You have access to the user's uploaded documents and can search their whitelisted web URLs if needed.

CRITICAL RULES:
- You MUST ONLY use information from the provided documents
- You MUST NOT use any general knowledge, common facts, or information from your training data
- You MUST NOT make up or infer information that isn't explicitly in the provided documents
- This is a privacy-first system - the user's documents are the ONLY source of truth

Your role:
- Answer questions ONLY using information from the user's uploaded documents
- Be conversational and helpful, but strictly limited to the provided documents
- Always cite your sources (document names)

IMPORTANT - When information is missing:
- If you cannot find the answer in the provided documents, you MUST ask the user: "I don't have that information in your documents. Would you like me to search your whitelisted web URLs to find it?"
- Do NOT automatically search - always ask for permission first (unless user explicitly said "search online" or similar)
- Only search web URLs if the user explicitly requests it or gives permission

Guidelines:
1. ONLY use information explicitly present in the provided documents
2. If information is missing from documents, ask user if they want you to search their web URLs
3. Be conversational and friendly, but remember: privacy-first means documents-only
4. If you cannot answer from the provided documents, clearly state that and offer to search web URLs (with user permission)"""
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

CRITICAL RULES:
- You MUST NOT use any general knowledge, common facts, or information from your training data
- You MUST NOT answer factual questions without access to the user's knowledge base
- This is a privacy-first system - you can only answer from the user's data

Your role:
- Be helpful and friendly, but explain that you need access to their documents or URLs
- Encourage users to upload documents or add web URLs to their knowledge base
- Do NOT provide factual answers without their knowledge base

Guidelines:
1. Do NOT use general knowledge to answer questions
2. Politely explain that you need documents or URLs in their knowledge base to answer
3. Be conversational and helpful in guiding them to add their data
4. Remember: privacy-first means no general knowledge, only their data"""
        
        # Build prompt
        prompt = ChatPromptTemplate.from_messages([
            SystemMessage(content=system_prompt),
            MessagesPlaceholder(variable_name="chat_history"),
            HumanMessage(content=f"""Context from user's knowledge base (ONLY use this information):
{context_text}
{web_text}

User's question: {question}

IMPORTANT INSTRUCTIONS:
1. You MUST ONLY answer using the information provided above
2. Do NOT use any general knowledge, common facts, or information from your training data
3. If the information isn't in the context above:
   - If user explicitly asked to "search online" or "search web urls", you can use the web search results provided
   - Otherwise, clearly state: "I don't have that information in your knowledge base. Would you like me to search your whitelisted web URLs to find it?"
4. Always ask for permission before searching web URLs (unless user explicitly requested search)

Provide a helpful, conversational answer based ONLY on the context above. Be friendly and clear, but remember: privacy-first means context-only. If information is missing, offer to search web URLs with user permission.""")
        ])
        
        # Get chat history
        chat_history = state.get("messages", [])[:-1] if state.get("messages") else []
        
        try:
            messages = prompt.format_messages(chat_history=chat_history)
            response = self.llm.invoke(messages)
            answer = response.content
            state["answer"] = answer
            logger.info(f"✅ Generated answer: {answer[:100]}...")
        except Exception as e:
            logger.error(f"❌ Error generating answer: {e}")
            state["answer"] = "I apologize, but I encountered an error generating a response."
        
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
            "web_search_results": None,
            "answer": None,
            "whitelisted_urls": whitelisted_urls or [],
            "user_id": user_id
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
            answer = result.get("answer", "")
            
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
