# 🧠 Thalamus: LLM Context Orchestrator & Cognitive Exoskeleton

**Stop sending the "token soup." Start orchestrating high-density cognitive flows based on Dependency Contracts.**

## 🚀 The Problem: Context Overflow & "Lost in the Middle"
Current LLM interactions (VS Code Copilot, OpenWebUI, etc.) suffer from a structural flaw: we send the entire chat history (the "soup") with every request. This leads to:
*   **"Lost in the Middle" Effect:** Models lose focus on crucial information drowned in conversational noise.
*   **Cross-Hallucinations:** SQL logic polluting CSS suggestions because the system lacks "watertight compartments".
*   **Latency & Costs:** Wasted tokens sending irrelevant history or conversational entropy.

## 💡 The Solution: A "Thalamus" for AI
**Thalamus** is not a simple proxy. It is an **Active Filter (Demultiplexer)** implemented in **n8n** that emulates a Senior Engineer's cognitive process. Instead of trying to remember everything, the system is designed to **actively filter and forget**.

### Core Concepts
*   **The Thalamus (n8n Orchestrator):** A dynamic pipeline that intercepts requests, performs **Topic Routing**, and decides what the LLM should "see".
*   **State Blackboard (Postgres + JSONB):** A persistent registry of **Dependency Contracts** (API signatures, DB schemas, active tasks). The LLM consults the *current state*, not the raw history.
*   **Episodic Memory (Qdrant RAG):** Semantic retrieval of history only when relevant to the active context, filtered by `topic_tag`.
*   **Gravity RAG:** A **radioactive decay** system for memory. Low-value messages (typos, small talk) lose "weight" over time and vanish from the context.

---

## 🛠 Architecture Stack
*   **Orchestrator:** [n8n](https://n8n.io/) (Visual logic for active filtering).
*   **Semantic Store:** [Postgres](https://www.postgresql.org/) (State management via JSONB and session logs).
*   **Vector Store:** [Qdrant](https://qdrant.tech/) (Long-term episodic memory).
*   **Client Compatibility:** VS Code (via BYOK/Copilot Chat/Continue), OpenWebUI, and any OpenAI-compatible client.

---

## 🛠 Technical Features

### 1. Dynamic Topic Routing
The system classifies every incoming message (e.g., Frontend, Backend, Infra). During retrieval, it queries Qdrant filtering **exclusively** for vectors with that tag, ensuring DB noise never disturbs UI development.

### 2. Idempotency & Uniqueness
We use the native `message_id` from the client as the **Primary Key** in Postgres and the **Point ID** in Qdrant. This ensures zero memory pollution even if a request is retried due to timeout.

### 3. Dependency Contracts
The LLM receives a "State Object" in its System Prompt, updated asynchronously. It knows exactly what to produce without reading 50 old messages:
```json
{
  "active_contracts": ["UserDTO", "AuthService"],
  "db_schema_entities": ["users", "sessions"],
  "current_focus": "Refactoring JWT logic"
}
```

---

## 🏃 Quick Setup

1.  **Infrastructure:** Spin up Postgres and Qdrant (On-premise recommended).
2.  **n8n Workflow:** Import the Thalamus orchestrator template.
3.  **Client Config (VS Code):** 
    *   Add an OpenAI-compatible provider.
    *   **Base URL:** `http://your-n8n-instance/webhook/v1/chat/completions`.
4.  **Start Coding:** Your "thalamus" will begin stripping the token soup in real-time.

---

## 🤝 Contributing
Built by developers who value "clean" mental models. If you want to implement **Gravitational Distance** algorithms for memory decay or improve **Auto-Branching** logic, join us!.