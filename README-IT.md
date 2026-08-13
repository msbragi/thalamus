# 🧠 Thalamus: LLM Context Orchestrator & Cognitive Exoskeleton

**Smetti di inviare il "brodo di token". Inizia a orchestrare flussi cognitivi ad alta densità basati su Contratti di Dipendenza.**

---

## 🚀 Il Problema: Sovraccarico del Contesto e "Lost in the Middle"
Le attuali integrazioni con gli LLM (VS Code Copilot, OpenWebUI, ecc.) soffrono di un difetto strutturale: inviano l'intera cronologia della chat (il "brodo") a ogni richiesta. Questo comporta:
* **Effetto "Lost in the Middle":** I modelli perdono la concentrazione sulle informazioni cruciali, annegate nel rumore conversazionale.
* **Allucinazioni Incrociate:** La logica SQL contamina i suggerimenti CSS perché il sistema manca di "compartimenti stagni".
* **Latenza e Costi:** Token sprecati inviando cronologie irrilevanti o entropia conversazionale.

---

## 💡 La Soluzione: Un "Talamo" per l'IA
**Thalamus** non è un semplice proxy. È un **Filtro Attivo (Demultiplexer)** integrato direttamente con **LiteLLM** tramite hook. Emula il processo cognitivo di un Senior Engineer: invece di cercare di ricordare tutto, il sistema è progettato per **filtrare attivamente e dimenticare**.

### Concetti Chiave
* **LiteLLM Gateway:** Il punto di ingresso centrale. Standardizza le chiamate API, gestisce la comunicazione con i client (VS Code, OpenWebUI) e si occupa del prompt caching.
* **Thalamus Core (Pre/Post Hooks):** Un microservizio leggero che intercetta i payload. "Sgrassa" il brodo di token, inietta il contesto e apprende dalla risposta.
* **Lavagna di Stato (Postgres + JSONB):** Un registro persistente di **Contratti di Dipendenza** (firme API, schemi DB, task attivi). L'LLM consulta lo *stato corrente*, non la cronologia grezza.
* **Memoria Episodica (Qdrant RAG):** Recupero semantico della cronologia solo quando pertinente al contesto attivo, filtrato per `topic_tag`.
* **Gravity RAG:** Un sistema di **decadimento radioattivo** per la memoria. I messaggi a basso valore (typo, small talk) perdono "peso" nel tempo e svaniscono dal contesto.

---

## 🛠 Stack Architetturale (Docker Compose)
* **Gateway:** [LiteLLM](https://github.com/BerriAI/litellm) (Standardizzazione, streaming e prompt caching).
* **Core Agent:** Microservizio (Python/Go) che implementa la logica di pre/post-hook.
* **Database:** [Postgres](https://www.postgresql.org/) (Gestione dello stato tramite JSONB, sessioni e log delle chat).
* **Vector Store:** [Qdrant](https://qdrant.tech/) (Memoria episodica a lungo termine).
* **Dashboard:** UI statica HTML/JS servita da Nginx per l'amministrazione, il controllo dei log e la gestione delle regole.

---

## 🏃‍♂️ Flusso Operativo della Pipeline

### 1. Pre-Hook (Sgrassatore e Iniezione dello Stato)
Quando un client (es. VS Code) invia un payload:
1. **Verifica Idempotenza:** Thalamus controlla il `message_id` in Postgres. Se esiste, restituisce la risposta memorizzata nella cache, evitando chiamate ridondanti all'LLM.
2. **Sgrassaggio Deterministico ("Sgrassatore"):** Rimuove il massiccio boilerplate XML (`<instructions>`, `<skills>`) usando regole Regex caricate dinamicamente da `system_config`.
3. **Iniezione della Lavagna di Stato:** Recupera la `state_blackboard` attiva per la sessione e la inietta come oggetto di stato denso nel system prompt.
4. **Topic Routing:** Interroga Qdrant filtrando esclusivamente per le memorie episodiche che corrispondono al `topic_tag` corrente (es. backend, database, frontend).

### 2. Post-Hook (Estrazione dello Stato e Apprendimento)
Una volta che l'LLM ha generato una risposta:
1. **Estrazione dei Contratti:** Thalamus analizza l'output dell'assistente per identificare i nuovi contratti architetturali stabiliti (schemi modificati, nuove dipendenze, task aggiornati).
2. **Aggiornamento della Lavagna di Stato:** I fatti estratti vengono salvati nel JSONB della `state_blackboard` in Postgres.
3. **Log e Decadimento (Decay):** Il messaggio viene archiviato in `chat_logs` con il calcolo del `token_count` reale e un `gravity_score` iniziale per regolarne il decadimento futuro.

---

## 📊 Punti Chiave dello Schema Database
Thalamus si basa su uno schema relazionale e stateful (`thalamus_schema`):
* **`contexts`:** Memorizza la `state_blackboard` (JSONB) contenente contratti attivi e schemi.
* **`sessions`:** Associa le singole sessioni client ai rispettivi domini architetturali.
* **`chat_logs`:** Gestisce la cronologia delle conversazioni, le metriche dei token e il `gravity_score`.
* **`system_config`:** Memorizza i pattern Regex dinamici per lo Sgrassatore, permettendo di aggiornare le regole al volo senza ricompilare il microservizio.

---

## ⚙️ Configurazione e Portabilità
Poiché le regole dello sgrassatore e le definizioni di routing sono esternalizzate in `system_config`, il microservizio Thalamus Core rimane completamente agnostico. Puoi passare da modelli cloud a modelli locali on-premise (come DeepSeek su Ollama) in modo trasparente.
