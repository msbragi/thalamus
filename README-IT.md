
# 🧠 Thalamus: LLM Context Orchestrator & Esoscheletro Cognitivo

**Smetti di inviare il "brodo di token". Inizia a orchestrare flussi cognitivi ad alta densità basati sui Contratti di Dipendenza.**

## 🚀 Il Problema: Context Overflow & "Lost in the Middle"
Le attuali interazioni con gli LLM (VS Code Copilot, OpenWebUI, ecc.) soffrono di un limite strutturale: inviamo l'intero storico della chat (il "brodo") ad ogni richiesta. Questo causa:
*   **Effetto "Lost in the Middle":** I modelli perdono il focus sulle informazioni cruciali annegate nel rumore conversazionale.
*   **Allucinazioni Incrociate:** La logica SQL inquina i suggerimenti CSS perché mancano "compartimenti stagni".
*   **Latenza e Costi:** Spreco di token per inviare cronologie irrilevanti o entropia.

## 💡 La Soluzione: Un "Talamo" per l'IA
**Thalamus** non è un semplice proxy. È un **Filtro Attivo (Demultiplexer)** implementato su **n8n** che emula il processo cognitivo di un Senior Engineer. Invece di ricordare tutto, il sistema è progettato per **filtrare e dimenticare attivamente**.

### Concetti Chiave
*   **Il Talamo (Orchestratore n8n):** Una pipeline dinamica che intercetta la richiesta, esegue il **Topic Routing** e decide cosa l'LLM deve "vedere".
*   **Lavagna di Stato (Postgres + JSONB):** Un registro persistente dei **Contratti di Dipendenza** (firme API, schemi DB, task attivi). L'LLM consulta lo *stato attuale*, non la storia grezza.
*   **Memoria Episodica (Qdrant RAG):** Recupero semantico dello storico solo se pertinente al contesto attivo, filtrato per `topic_tag`.
*   **Gravity RAG:** Un sistema di **decadimento radioattivo** della memoria. I messaggi a basso valore perdono "peso" nel tempo e spariscono dal contesto.

---

## 🛠 Architecture Stack
*   **Orchestrator:** [n8n](https://n8n.io/) (Logica visuale per il filtraggio attivo).
*   **Semantic Store:** [Postgres](https://www.postgresql.org/) (Gestione stato via JSONB e log di sessione).
*   **Vector Store:** [Qdrant](https://qdrant.tech/) (Memoria episodica a lungo termine).
*   **Client Compatibility:** VS Code (via BYOK/Copilot Chat/Continue), OpenWebUI e qualsiasi client OpenAI-compatible.

---

## 🛠 Features Tecniche

### 1. Topic Routing Dinamico
Il sistema classifica ogni messaggio in ingresso (es. Frontend, Backend, Infra). In fase di retrieval, interroga Qdrant filtrando **esclusivamente** i vettori con quel tag: il rumore del database non disturberà mai lo sviluppo della UI.

### 2. Idempotenza e Univocità
Utilizziamo il `message_id` nativo del client come **Primary Key** su Postgres e come **Point ID** su Qdrant. Questo garantisce zero inquinamento della memoria in caso di retry automatici.

### 3. Contratti di Dipendenza
L'LLM riceve nel System Prompt un oggetto JSON aggiornato asincronamente. Sa esattamente cosa produrre senza dover rileggere 50 vecchi messaggi:
```json
{
  "active_contracts": ["UserDTO", "AuthService"],
  "db_schema_entities": ["users", "sessions"],
  "current_focus": "Refactoring JWT logic"
}
```

---

## 🏃 Setup Rapido

1.  **Infrastruttura:** Solleva un'istanza di Postgres e Qdrant (On-premise consigliato).
2.  **Workflow n8n:** Importa il template dell'orchestratore Thalamus.
3.  **Configurazione Client (VS Code):** 
    *   Aggiungi un provider OpenAI-compatible.
    *   **Base URL:** `http://tua-istanza-n8n/webhook/v1/chat/completions`.
4.  **Start Coding:** Il tuo talamo inizierà a sgrassare il "brodo di token" in tempo reale.

---

## 🤝 Contribuire
Progetto nato per chi crede nei modelli mentali "clean". Se vuoi implementare algoritmi di **Distanza Gravitazionale** o migliorare la logica di **Auto-Branching**, unisciti a noi!.