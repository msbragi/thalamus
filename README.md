# 🧠 Thalamus: LLM Context Orchestrator & Cognitive Exoskeleton

**Stop sending the "token soup." Start orchestrating high-density cognitive flows based on Active Prompt Reconstruction.**

---

### ⚠️ Project Status: Work In Progress (Flow-Tested Concept)
*Thalamus is currently a highly experimental, open-source concept. **The orchestration infrastructure (FastAPI, Postgres, Qdrant, and LiteLLM) is fully scaffolded and containerized via Docker, but currently only the logical communication flow has been validated.** It is not yet a plug-and-play production assistant. We are actively developing the core agentic reasoning loops and state blackboard patch synchronization.*

---

## 🚀 The Problem: Context Overflow & "Lost in the Middle"

Current LLM-IDE integrations (VS Code Copilot, Continue, OpenWebUI) suffer from a structural flaw: they treat the LLM's context window as an hard disk rather than RAM. Every single query sends up to **150KB+ of unformatted "Token Soup"** (redundant system prompts, static tool definitions, full unstructured chat histories, and massive directory trees).

This approach causes:
*   **"Lost in the Middle" Effect:** Models lose surgical focus on code details when drowned in conversational noise.
*   **High Prefill Latency:** Devastating for developers running local models (like DeepSeek-R1 or Llama-3) on dedicated unified-memory hardware (e.g., AMD Strix Halo), where VRAM and memory bandwidth are premium.
*   **Semantic Interference:** Pure vector search (RAG) is mathematically prone to false recalls and context pollution (e.g., UI styles polluting backend SQL logic) under heavy load.

---

## 💡 The Solution: An Active Cognitive Gateway

**Thalamus** acts as an active, independent cognitive gateway positioned between your IDE client and the inference engine. Inspired by the human brain's thalamus—which filters and gates sensory inputs before they reach the cortex—this system is designed to **actively select, structure, and forget**.

![Pipeline](thalamus_flow.png)


### Core Architectural Pillars

1.  **Tabula Rasa (Active Prompt Reconstruction):** Instead of cleaning client payloads with brittle, passive regex rules, Thalamus intercept the API call, drops the entire vendor-specific boilerplate, and rebuilds a pristine prompt from scratch.
2.  **State Blackboard (Postgres + JSONB):** A persistent, centralized database schema storing active "Dependency Contracts" (verified DB schemas, active system contracts, current subtask, and working files). The LLM reads a deterministic snapshot of the project state, not the chaotic history of how it got there.
3.  **Episodic Memory (Qdrant Vector DB via Topic Routing):** Historical logs are embedded and retrieved dynamically. Retrieval is strictly isolated by `topic_tag` (e.g., `#database`, `#frontend`), ensuring zero cross-context contamination.
4.  **Flexible Sgrassatore (Optional Degreaser):** A non-mandatory payload parser extracts relevant developer-selected blocks or files without breaking the pipeline if the client update breaks the XML structure.
5.  **Gravity RAG:** A radioactive decay mathematical formula applied to session logs. Trivial chat messages (typos, pleasantries) lose context weight over time and get evicted from the active rolling history.

---

## 🛠 Tech Stack

*   **Runtime:** [FastAPI](https://fastapi.tiangolo.com/) (High-performance async Python middleware).
*   **API Gateway:** [LiteLLM](https://github.com/BerriAI/litellm) (Agnostic proxy handling multi-provider routing and standardized hook endpoints).
*   **State & Logs:** [PostgreSQL](https://www.postgresql.org/) (JSONB transaction states, idempotency caching, and sliding-window logs).
*   **Vector Database:** [Qdrant](https://qdrant.tech/) (Fast semantic memory storage with metadata filtering).
*   **Target Inference:** Ollama / Llama.cpp (optimized for local deployment).

---

## 🛠 Key Technical Patterns

### 1. Idempotency and State Safety
We map the IDE client’s native `message_id` as the **Primary Key** in PostgreSQL and the **Point ID** in Qdrant. This ensures zero state pollution or duplicate operations on network retries.

### 2. Dependency Contracts (Active State)
The LLM does not need to parse 50 messages to understand your active stack. It receives a clean JSON object injection in its system prompt:

```json
{
  "active_contracts": ["UserDTO", "AuthService"],
  "db_schema_entities": ["users", "sessions"],
  "current_focus": "Refactoring JWT logic"
}
```

### 3. Bidirectional Hook Cycle
*   **Pre-Hook:** Intercepts client payload, validates idempotency, fetches active blackboard, queries episodic memory, and compiles the dense prompt.
*   **Post-Hook:** Listens to LLM response, parses the `<thalamus_update>` contract block, applies atomic JSONB patches to PostgreSQL, and logs the cleaned chat turn.

---

## 🏃 Getting Started (Under Development)

We currently provide a Docker-Compose configuration to spin up the entire isolated network:

1. Clone the repository:
   ```bash
   git clone https://github.com/msbragi/thalamus.git
   cd thalamus
   ```
2. Build and launch the database, vector store, and FastAPI microservice:
   ```bash
   docker-compose up --build
   ```
3. Configure your local client (e.g., Continue in VS Code) to point to the LiteLLM gateway proxy endpoint.

---

🤝 Contributing
We are looking for developers, AI engineers, and system architects passionate about local LLM optimization and cognitive architectures. Outstanding areas of research and active tasks include:

- Gravity RAG decay curves: Implementing the math behind log decay.
- Blackboard conflict resolution: Designing symbolic guardrails to prevent the LLM from writing corrupt configurations to the JSONB state.
- Multi-Model Prompt Tuning: Developing dynamic DB-based system configurations for specific local architectures (e.g., tuning contract adherence specifically for DeepSeek-R1 vs Llama-3).

---

Check out our [Contribution Guidelines](CONTRIBUTING.md) or open an Issue to join the architectural debate.

---