# 🧠 Thalamus: LLM Context Orchestrator & Cognitive Exoskeleton

**Stop sending the "token soup." Start orchestrating high-density cognitive flows based on Dependency Contracts.**

---

## 🚀 The Problem: Context Overflow & "Lost in the Middle"
Current LLM interactions (VS Code Copilot, OpenWebUI, etc.) suffer from a structural flaw: they send the entire chat history (the "soup") with every request. This leads to:
* **"Lost in the Middle" Effect:** Models lose focus on crucial information drowned in conversational noise.
* **Cross-Hallucinations:** SQL logic polluting CSS suggestions because the system lacks "watertight compartments".
* **Latency & Costs:** Wasted tokens sending irrelevant history or conversational entropy.

---

## 💡 The Solution: A "Thalamus" for AI
**Thalamus** is not a simple proxy. It is an **Active Filter (Demultiplexer)** integrated directly with **LiteLLM** via hooks. It emulates a Senior Engineer's cognitive process: instead of trying to remember everything, the system is designed to **actively filter and forget**.

### Core Concepts
* **LiteLLM Gateway:** The central entry point. It standardizes API calls, manages the communication with clients (VS Code, OpenWebUI) and handles prompt caching.
* **Thalamus Core (Pre/Post Hooks):** A lightweight microservice that intercepts payloads. It sgrasses (cleans) the token soup, injects context, and learns from the response.
* **State Blackboard (Postgres + JSONB):** A persistent registry of **Dependency Contracts** (API signatures, DB schemas, active tasks). The LLM consults the *current state*, not the raw history.
* **Episodic Memory (Qdrant RAG):** Semantic retrieval of history only when relevant to the active context, filtered by `topic_tag`.
* **Gravity RAG:** A radioactive decay system for memory. Low-value messages (typos, small talk) lose "weight" over time and vanish from the context.

---

## 🛠 Architecture Stack (Docker Compose)
* **Gateway:** [LiteLLM](https://github.com/BerriAI/litellm) (Standardization, streaming, and prompt caching).
* **Core Agent:** Microservice (Python/Go) implementing the pre/post-hook logic.
* **Database:** [Postgres](https://www.postgresql.org/) (State management via JSONB, sessions, and chat logs).
* **Vector Store:** [Qdrant](https://qdrant.tech/) (Long-term episodic memory).
* **Dashboard:** HTML/JS static UI served via Nginx for administration, log check-ups, and rule management.

---

## 🏃‍♂️ Pipeline Flow

### 1. Pre-Hook (Sgrassatore & State Injection)
When a client (e.g., VS Code) sends a payload:
1. **Idempotency Check:** Thalamus checks the `message_id` in Postgres. If it exists, it returns the cached response, preventing redundant LLM calls.
2. **Deterministic Degreasing ("Sgrassatore"):** It strips out massive XML boilerplate (`<instructions>`, `<skills>`) using regex rules dynamically loaded from `system_config`.
3. **Blackboard Injection:** It retrieves the active `state_blackboard` for the session and injects it as a dense state object in the system prompt.
4. **Topic Routing:** It queries Qdrant filtering exclusively for episodic memories matching the current `topic_tag` (e.g., backend, database, frontend).

### 2. Post-Hook (State Extraction & Learning)
Once the LLM generates a response:
1. **Contract Extraction:** Thalamus parses the assistant's output to identify newly established architectural contracts (modified schemas, new dependencies, updated tasks).
2. **Blackboard Update:** The extracted facts are committed to the JSONB `state_blackboard` in Postgres.
3. **Log & Decay:** The message is archived in `chat_logs` with a calculated `token_count` and an initial `gravity_score` to govern its decay timeline.

---

## 📊 Database Schema Highlights
Thalamus relies on a relational, stateful schema (`thalamus_schema`):
* **`contexts`:** Stores the `state_blackboard` (JSONB) containing active contracts and schemas.
* **`sessions`:** Maps individual client sessions to their respective architectural domains.
* **`chat_logs`:** Manages conversation history, token metrics, and `gravity_score`.
* **`system_config`:** Stores dynamic regex patterns for the Sgrassatore, allowing rules to be updated on-the-fly without rebuilding the microservice.

---

## ⚙️ Configuration & Portability
Because sgrassatore rules and routing definitions are externalized in `system_config`, the Thalamus Core microservice remains completely agnostic. You can transition from cloud models to on-premise local models (like DeepSeek on Ollama) seamlessly.