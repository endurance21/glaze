from langchain_community.llms import Ollama
from langchain.memory import ConversationBufferMemory
from langchain.prompts import PromptTemplate
from typing import AsyncGenerator, List, Dict, Optional
import json

class ChatService:
    def __init__(self):
        self.llm = Ollama(model="llama2", temperature=0.7)
        self.memory_store = {}
        self.retriever = None  # Will be set by document processor
        self.scraper_service = None  # Will be set to access Tavily
        
    def set_retriever(self, retriever):
        """Set the retriever for RAG"""
        self.retriever = retriever
    
    def set_scraper_service(self, scraper_service):
        """Set the scraper service for Tavily search"""
        self.scraper_service = scraper_service
    
    async def stream_chat(
        self,
        message: str,
        history: List[Dict],
        message_id: str
    ) -> AsyncGenerator[tuple[str, Optional[Dict]], None]:
        """Stream chat response with RAG"""
        
        # Build conversation history
        chat_history = []
        for msg in history:
            if msg.get("role") == "user":
                chat_history.append(("Human", msg.get("content", "")))
            elif msg.get("role") == "assistant":
                chat_history.append(("Assistant", msg.get("content", "")))
        
        # Create memory for this conversation
        if message_id not in self.memory_store:
            self.memory_store[message_id] = ConversationBufferMemory(
                memory_key="chat_history",
                return_messages=True
            )
        
        memory = self.memory_store[message_id]
        
        # Create prompt template
        template = """Use the following pieces of context to answer the question at the end. 
        If you don't know the answer, just say that you don't know, don't try to make up an answer.
        Use three sentences maximum and keep the answer concise.

        Context: {context}

        Question: {question}

        Helpful Answer:"""
        
        QA_PROMPT = PromptTemplate(
            template=template,
            input_variables=["context", "question"]
        )
        
        try:
            context = ""
            sources = []
            
            # Try to get relevant documents from vector store
            if self.retriever:
                try:
                    docs = self.retriever.get_relevant_documents(message)
                    if docs and len(docs) > 0:
                        # Build context from vector store
                        context = "\n\n".join([doc.page_content for doc in docs])
                        
                        for doc in docs:
                            sources.append({
                                "id": doc.metadata.get("doc_id", doc.metadata.get("id", "")),
                                "content": doc.page_content[:200] + "...",
                                "document": doc.metadata.get("source", "Unknown"),
                                "page": doc.metadata.get("page", None),
                                "score": 0.8
                            })
                except Exception as e:
                    print(f"Error retrieving from vector store: {e}")
            
            # If no context from vector store, try Tavily web search
            if not context and self.scraper_service and self.scraper_service.tavily:
                try:
                    web_results = self.scraper_service.search_web(message)
                    if web_results:
                        # Build context from web search results
                        web_contexts = []
                        for result in web_results[:3]:  # Use top 3 results
                            if isinstance(result, dict):
                                content = result.get("content", result.get("snippet", ""))
                                url = result.get("url", result.get("link", ""))
                                if content:
                                    web_contexts.append(content)
                                    sources.append({
                                        "id": url,
                                        "content": content[:200] + "...",
                                        "document": url,
                                        "page": None,
                                        "score": result.get("score", 0.7)
                                    })
                        if web_contexts:
                            context = "\n\n".join(web_contexts)
                except Exception as e:
                    print(f"Error with Tavily search: {e}")
            
            # Generate response
            if context:
                # Create prompt with context
                full_prompt = QA_PROMPT.format(context=context, question=message)
            else:
                # No context available, just answer the question
                full_prompt = f"Human: {message}\nAssistant:"
            
            # Stream LLM response
            response_text = ""
            for chunk in self.llm.stream(full_prompt):
                response_text += chunk
                yield (chunk, None)
            
            # Update memory
            memory.chat_memory.add_user_message(message)
            memory.chat_memory.add_ai_message(response_text)
            
            # Yield sources at the end
            for source in sources:
                yield ("", source)
                
        except Exception as e:
            error_msg = f"Error generating response: {str(e)}"
            yield (error_msg, None)

