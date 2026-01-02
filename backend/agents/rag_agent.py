"""LangGraph RAG Agent with self-correction capabilities."""
from typing import TypedDict, Annotated, List, Optional, AsyncGenerator
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.documents import Document
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver
try:
    from langgraph.graph.message import add_messages
except ImportError:
    # Fallback for different langgraph versions
    def add_messages(left, right):
        return left + right
import operator
import asyncio

from services.vector_store import vector_store_service
from services.llm_service import llm_service
from services.web_search import web_search_service
from core.logging import get_logger
from core.exceptions import RetrievalError, LLMError
from config import settings

logger = get_logger(__name__)


class AgentState(TypedDict):
    """State for the RAG agent."""
    messages: Annotated[List, add_messages]
    question: str
    context: List[Document]
    answer: Optional[str]
    corrected_answer: Optional[str]
    iterations: int
    needs_correction: bool
    web_search_results: Optional[List[dict]]


class RAGAgent:
    """RAG Agent with self-correction using LangGraph."""
    
    def __init__(self):
        self.memory = MemorySaver()
        self.graph = self._build_graph()
    
    def _build_graph(self) -> StateGraph:
        """Build the LangGraph agent graph."""
        workflow = StateGraph(AgentState)
        
        # Add nodes
        workflow.add_node("retrieve", self._retrieve_documents)
        workflow.add_node("web_search", self._web_search)
        workflow.add_node("generate_answer", self._generate_answer)
        workflow.add_node("self_correct", self._self_correct)
        workflow.add_node("finalize", self._finalize)
        
        # Set entry point
        workflow.set_entry_point("retrieve")
        
        # Add edges
        workflow.add_conditional_edges(
            "retrieve",
            self._should_use_web_search,
            {
                "web_search": "web_search",
                "generate": "generate_answer"
            }
        )
        
        workflow.add_edge("web_search", "generate_answer")
        
        workflow.add_conditional_edges(
            "generate_answer",
            self._should_correct,
            {
                "correct": "self_correct",
                "finalize": "finalize"
            }
        )
        
        workflow.add_edge("self_correct", "finalize")
        workflow.add_edge("finalize", END)
        
        return workflow.compile(checkpointer=self.memory)
    
    def _retrieve_documents(self, state: AgentState) -> AgentState:
        """Retrieve relevant documents from vector store."""
        try:
            question = state["question"]
            logger.info(f"Retrieving documents for question: {question[:50]}...")
            
            # Get relevant documents
            docs = vector_store_service.similarity_search_with_score(
                query=question,
                k=settings.top_k_retrieval
            )
            
            # Extract documents and filter by score
            filtered_docs = [doc for doc, score in docs]
            
            state["context"] = filtered_docs
            logger.info(f"Retrieved {len(filtered_docs)} documents")
            
            return state
            
        except Exception as e:
            logger.error(f"Error retrieving documents: {e}", exc_info=True)
            state["context"] = []
            return state
    
    def _should_use_web_search(self, state: AgentState) -> str:
        """Determine if web search should be used."""
        if not settings.enable_web_search:
            return "generate"
        
        # Use web search if no context or very few documents
        if len(state.get("context", [])) < 2:
            logger.info("Insufficient context, using web search")
            return "web_search"
        
        return "generate"
    
    def _web_search(self, state: AgentState) -> AgentState:
        """Perform web search using Tavily."""
        try:
            question = state["question"]
            logger.info(f"Performing web search for: {question[:50]}...")
            
            results = web_search_service.search(question)
            state["web_search_results"] = results
            
            # Convert web results to documents
            web_docs = []
            for result in results[:3]:
                doc = Document(
                    page_content=result.get("content", result.get("snippet", "")),
                    metadata={
                        "source": result.get("url", result.get("link", "")),
                        "title": result.get("title", ""),
                        "score": result.get("score", 0.7)
                    }
                )
                web_docs.append(doc)
            
            # Combine with existing context
            state["context"].extend(web_docs)
            logger.info(f"Added {len(web_docs)} web search results")
            
            return state
            
        except Exception as e:
            logger.error(f"Error in web search: {e}", exc_info=True)
            state["web_search_results"] = []
            return state
    
    def _generate_answer(self, state: AgentState) -> AgentState:
        """Generate answer using LLM."""
        try:
            question = state["question"]
            context_docs = state.get("context", [])
            
            # Build context from documents
            context_text = "\n\n".join([
                f"[Source {i+1}]: {doc.page_content}"
                for i, doc in enumerate(context_docs)
            ])
            
            # Create prompt
            prompt_template = ChatPromptTemplate.from_messages([
                SystemMessage(content="""You are a helpful AI assistant that answers questions based on the provided context.
                - Use the context to provide accurate, detailed answers
                - Cite sources when possible
                - If the context doesn't contain enough information, say so
                - Be concise but comprehensive"""),
                MessagesPlaceholder(variable_name="chat_history"),
                HumanMessage(content=f"""Context:
{context_text}

Question: {question}

Provide a detailed answer based on the context above.""")
            ])
            
            # Get chat history
            chat_history = state.get("messages", [])[-4:]  # Last 4 messages
            
            # Format prompt
            formatted_prompt = prompt_template.format_messages(
                chat_history=chat_history,
                question=question
            )
            
            # Generate answer
            logger.info("Generating answer...")
            answer = llm_service.invoke(formatted_prompt[0].content)
            
            state["answer"] = answer
            state["iterations"] = state.get("iterations", 0) + 1
            
            logger.info(f"Generated answer (length: {len(answer)})")
            
            return state
            
        except Exception as e:
            logger.error(f"Error generating answer: {e}", exc_info=True)
            raise LLMError(f"Failed to generate answer: {str(e)}")
    
    def _should_correct(self, state: AgentState) -> str:
        """Determine if answer needs correction."""
        if not settings.enable_self_correction:
            return "finalize"
        
        iterations = state.get("iterations", 0)
        if iterations >= settings.max_iterations:
            return "finalize"
        
        # Check if correction is needed
        answer = state.get("answer", "")
        if not answer or len(answer) < 50:
            return "correct"
        
        # Use LLM to evaluate if correction is needed
        try:
            evaluation_prompt = f"""Evaluate if this answer needs correction:
            
Question: {state['question']}
Answer: {answer}

Does this answer:
1. Directly address the question?
2. Use information from the context?
3. Seem complete and accurate?

Respond with only "YES" if correction is needed, "NO" if the answer is good."""
            
            evaluation = llm_service.invoke(evaluation_prompt)
            needs_correction = "YES" in evaluation.upper()
            
            state["needs_correction"] = needs_correction
            
            if needs_correction:
                logger.info("Answer needs correction")
                return "correct"
            else:
                logger.info("Answer is satisfactory")
                return "finalize"
                
        except Exception as e:
            logger.warning(f"Error in self-correction evaluation: {e}")
            return "finalize"
    
    def _self_correct(self, state: AgentState) -> AgentState:
        """Self-correct the answer."""
        try:
            question = state["question"]
            original_answer = state.get("answer", "")
            context_docs = state.get("context", [])
            
            # Build context
            context_text = "\n\n".join([
                f"[Source {i+1}]: {doc.page_content}"
                for i, doc in enumerate(context_docs)
            ])
            
            # Correction prompt
            correction_prompt = f"""You previously answered this question, but the answer may need improvement.

Original Question: {question}

Original Answer: {original_answer}

Context:
{context_text}

Please provide an improved, corrected answer that:
1. Better addresses the question
2. Uses more relevant information from the context
3. Is more accurate and complete

Corrected Answer:"""
            
            logger.info("Self-correcting answer...")
            corrected_answer = llm_service.invoke(correction_prompt)
            
            state["corrected_answer"] = corrected_answer
            state["answer"] = corrected_answer  # Update answer
            state["iterations"] = state.get("iterations", 0) + 1
            
            logger.info("Answer corrected successfully")
            
            return state
            
        except Exception as e:
            logger.error(f"Error in self-correction: {e}", exc_info=True)
            # Return original answer if correction fails
            return state
    
    def _finalize(self, state: AgentState) -> AgentState:
        """Finalize the answer."""
        final_answer = state.get("corrected_answer") or state.get("answer", "")
        state["answer"] = final_answer
        
        # Add to messages
        if "messages" not in state:
            state["messages"] = []
        
        state["messages"].append(HumanMessage(content=state["question"]))
        state["messages"].append(AIMessage(content=final_answer))
        
        logger.info("Answer finalized")
        return state
    
    async def run(
        self,
        question: str,
        chat_history: Optional[List] = None,
        config: Optional[dict] = None
    ) -> dict:
        """Run the agent."""
        try:
            # Initialize state
            initial_state = {
                "messages": chat_history or [],
                "question": question,
                "context": [],
                "answer": None,
                "corrected_answer": None,
                "iterations": 0,
                "needs_correction": False,
                "web_search_results": None
            }
            
            # Run the graph
            config = config or {"configurable": {"thread_id": "default"}}
            final_state = await self.graph.ainvoke(initial_state, config)
            
            return {
                "answer": final_state.get("answer", ""),
                "sources": self._extract_sources(final_state.get("context", [])),
                "iterations": final_state.get("iterations", 0),
                "used_web_search": final_state.get("web_search_results") is not None
            }
            
        except Exception as e:
            logger.error(f"Error running agent: {e}", exc_info=True)
            raise
    
    def _extract_sources(self, documents: List[Document]) -> List[dict]:
        """Extract source information from documents."""
        sources = []
        for doc in documents:
            sources.append({
                "id": doc.metadata.get("id", ""),
                "content": doc.page_content[:200] + "..." if len(doc.page_content) > 200 else doc.page_content,
                "document": doc.metadata.get("source", "Unknown"),
                "page": doc.metadata.get("page"),
                "score": doc.metadata.get("score", 0.8)
            })
        return sources
    
    async def stream(
        self,
        question: str,
        chat_history: Optional[List] = None,
        config: Optional[dict] = None
    ) -> AsyncGenerator[str, None]:
        """Stream the agent response."""
        try:
            # Run the agent to get the answer
            result = await self.run(question, chat_history, config)
            
            # Stream the answer character by character for real-time feel
            answer = result.get("answer", "")
            for char in answer:
                yield char
                # Small delay for smoother streaming (optional)
                await asyncio.sleep(0.01)
                
        except Exception as e:
            logger.error(f"Error streaming agent response: {e}", exc_info=True)
            yield f"Error: {str(e)}"

