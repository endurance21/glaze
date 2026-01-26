# Technical Architecture: Personal AI Assistant

A high-performance, enterprise-grade RAG (Retrieval-Augmented Generation) system orchestrated via **LangGraph**. This assistant leverages multi-source retrieval, autonomous web search fallback, and a recursive self-correction loop to ensure maximum response accuracy.

## Core LangGraph Workflow

The agent operates as a state-aware directed graph, ensuring each request passes through a rigorous validation and refinement pipeline.

```mermaid
graph TD
    Start((Start)) --> Retrieve[Retrieve Documents]
    Retrieve -->|Need More Info?| WebSearch[Web Search]
    Retrieve -->|Sufficient| Generate[Generate Answer]
    WebSearch --> Generate
    Generate -->|Logic Check| Evaluate{Needs Correction?}
    Evaluate -->|Yes| Correct[Self-Correct]
    Evaluate -->|No| Finalize[Finalize Answer]
    Correct --> Finalize
    Finalize --> End((End))

    style Retrieve fill:#003366,stroke:#00ccff,color:#fff
    style WebSearch fill:#664400,stroke:#ffcc00,color:#fff
    style Correct fill:#440044,stroke:#ff00ff,color:#fff
    style Finalize fill:#004400,stroke:#00ff00,color:#fff
```

## Node Descriptions & Visualizations

````carousel
![RAG Retrieval Node](/Users/divyanshuraj/.gemini/antigravity/brain/40ef48e2-4a6b-49df-9455-db0d31dea700/rag_retrieval_node_1769442286527.png)
### 1. Retrieve Node
Performs high-dimensional similarity searches against a **Pinecone** vector database. It extracts the most relevant semantic context from your private document corpus to ground the LLM's response.
<!-- slide -->
![Web Search Node](/Users/divyanshuraj/.gemini/antigravity/brain/40ef48e2-4a6b-49df-9455-db0d31dea700/web_search_node_1769442304794.png)
### 2. Web Search Node
Triggered automatically when local context is insufficient. Utilizes the **Tavily API** to perform targeted web crawls, enriching the prompt with real-time external data.
<!-- slide -->
![Self-Correction Node](/Users/divyanshuraj/.gemini/antigravity/brain/40ef48e2-4a6b-49df-9455-db0d31dea700/self_correction_node_1769442326104.png)
### 3. Self-Correction Node
Internal LLM logic agent evaluates the generated response against the context. If hallucinations or inaccuracies are detected, it re-enters the generation loop with specific refinement instructions.
<!-- slide -->
![Final Answer Node](/Users/divyanshuraj/.gemini/antigravity/brain/40ef48e2-4a6b-49df-9455-db0d31dea700/final_answer_node_1769442347922.png)
### 4. Finalize Node
Synthesizes the corrected content, adds necessary source citations, and formats the final payload for the UI. Ensures the user receives a polished, verified insight.
````

## Tech Stack
- **Framework**: FastAPI (Async)
- **Orchestration**: LangGraph / LangChain
- **LLM**: Ollama (LLaMA 3)
- **Vector DB**: Pinecone
- **Search**: Tavily
- **Database**: Supabase
