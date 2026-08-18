# 🧠 Thalamus: Orchestratore di Contesto LLM & Esoscheletro Cognitivo

**Smetti di inviare il "minestrone di token". Inizia a orchestrare flussi cognitivi ad alta densità basati sulla Ricostruzione Attiva del Prompt.**

---

### ⚠️ Stato del Progetto: Work In Progress (Flusso logico testato)
*Thalamus è attualmente un concetto open-source altamente sperimentale. **L'infrastruttura di orchestrazione (FastAPI, Postgres, Qdrant e LiteLLM) è interamente strutturata e containerizzata tramite Docker, ma al momento è stato validato esclusivamente il flusso logico di comunicazione.** Non è ancora un assistente pronto all'uso per la produzione quotidiana. Stiamo attivamente sviluppando i loop cognitivi principali dell'agente e la sincronizzazione delle modifiche di stato sulla lavagna (blackboard).*

---

## 🚀 Il Problema: Context Overflow & "Lost in the Middle"

Le attuali integrazioni LLM-IDE (VS Code Copilot, Continue, OpenWebUI) soffrono di un difetto strutturale: trattano la context window dell'LLM come se fosse un disco rigido invece della RAM. Ogni singola query invia oltre **150KB+ di "Minestrone di Token"** non strutturato (system prompt ridondanti, definizioni statiche di strumenti, cronologia di chat grezza e alberi di directory mastodontici).

Questo approccio causa:
*   **Effetto "Lost in the Middle":** I modelli perdono precisione chirurgica sui dettagli del codice perché annegati nel rumore conversazionale.
*   **Alta Latenza di Prefill:** Devastante per gli sviluppatori che eseguono modelli locali (come DeepSeek-R1 o Llama-3) su hardware dedicato a memoria unificata (es. AMD Strix Halo), dove la VRAM e la larghezza di banda della memoria sono risorse preziose.
*   **Interferenza Semantica:** La pura ricerca vettoriale (RAG) è matematicamente incline a falsi richiami e inquinamento del contesto (es. stili UI che inquinano la logica SQL del backend) sotto carico.

---

## 💡 La Soluzione: Un Gateway Cognitivo Attivo

**Thalamus** agisce come un gateway cognitivo attivo e indipendente posizionato tra il client IDE e il motore di inferenza. Ispirato al talamo del cervello umano — che filtra e regola gli input sensoriali prima che raggiungano la corteccia — questo sistema è progettato per **selezionare, strutturare e dimenticare attivamente**.

![Pipeline](thalamus_flow.png)


### Pilastri Architetturali

1.  **Tabula Rasa (Ricostruzione Attiva del Prompt):** Invece di ripulire passivamente i payload del client con fragili regole regex, Thalamus intercetta la chiamata API, scarta interamente il boilerplate specifico del vendor e ricostruisce un prompt immacolato da zero.
2.  **Lavagna di Stato (State Blackboard in Postgres + JSONB):** Un registro persistente e centralizzato che memorizza i "Contratti di Dipendenza" attivi (schemi DB verificati, contratti API attivi, task corrente e file di lavoro). L'LLM legge uno snapshot deterministico dello stato del progetto, non la caotica cronologia di come ci è arrivato.
3.  **Memoria Episodica (Qdrant Vector DB via Topic Routing):** I log storici vengono vettorializzati e recuperati dinamicamente. Il recupero è rigorosamente isolato tramite `topic_tag` (es. `#database`, `#frontend`), garantendo zero contaminazione incrociata del contesto.
4.  **Sgrassatore Flessibile (Opzionale):** Un parser di payload non obbligatorio estrae blocchi di codice selezionati dallo sviluppatore o file di riferimento, senza interrompere la pipeline se gli aggiornamenti del client rompono la struttura XML proprietaria.
5.  **Gravity RAG:** Una formula matematica di decadimento radioattivo applicata ai log di sessione. I messaggi banali della chat (refusi, convenevoli) perdono peso contestuale nel tempo e vengono sfrattati dalla cronologia attiva.

---

## 🛠 Tech Stack

*   **Runtime:** [FastAPI](https://fastapi.tiangolo.com/) (Middleware Python asincrono ad alte prestazioni).
*   **API Gateway:** [LiteLLM](https://github.com/BerriAI/litellm) (Proxy agnostico che gestisce il routing multi-provider e gli endpoint standardizzati degli hook).
*   **Stato & Log:** [PostgreSQL](https://www.postgresql.org/) (Stati delle transazioni JSONB, caching per idempotenza e log sliding-window).
*   **Vector Database:** [Qdrant](https://qdrant.tech/) (Database vettoriale veloce per la memoria episodica con filtraggio dei metadati).
*   **Inference Target:** Ollama / Llama.cpp (ottimizzato per deploy locale).

---

## 🛠 Pattern Tecnici Chiave

### 1. Idempotenza e Sicurezza dello Stato
Mappiamo il `message_id` nativo del client IDE come **Primary Key** in PostgreSQL e come **Point ID** in Qdrant. Questo garantisce zero inquinamento dello stato o operazioni duplicate in caso di retry di rete dovuto a timeout.

### 2. Contratti di Dipendenza (Stato Attivo)
L'LLM non ha bisogno di analizzare 50 messaggi per comprendere il tuo stack attivo. Riceve un'iniezione pulita di un oggetto JSON nel suo system prompt:
```json
{
  "active_contracts": ["UserDTO", "AuthService"],
  "db_schema_entities": ["users", "sessions"],
  "current_focus": "Rifattorizzazione logica JWT"
}
```

### 3. Ciclo Bidirezionale degli Hook
*   **Pre-Hook:** Intercetta il payload del client, valida l'idempotenza, recupera la blackboard attiva, interroga la memoria episodica e compila il prompt denso.
*   **Post-Hook:** Ascolta la risposta dell'LLM, esegue il parsing del blocco contratto `<thalamus_update>`, applica patch JSONB atomiche su PostgreSQL e logga il turno di chat sgrassato.

---

## 🏃 Primi Passi (In Fase di Sviluppo)

Attualmente forniamo una configurazione Docker-Compose per avviare l'intera rete isolata:

1. Clona il repository:
   ```bash
   git clone https://github.com/msbragi/thalamus.git
   cd thalamus
   ```
2. Costruisci e avvia il database, il vector store e il microservizio FastAPI:
   ```bash
   docker-compose up --build
   ```
3. Configura il tuo client locale (es. Continue in VS Code) per puntare all'endpoint proxy del gateway LiteLLM.

---

🤝 Contribuire
Siamo alla ricerca di sviluppatori, ingegneri AI e architetti software appassionati di ottimizzazione locale di LLM e architetture cognitive. Le aree di ricerca attive e i task aperti includono:

- Curve di decadimento Gravity RAG: Implementare la logica matematica dietro il decadimento dei log.
- Risoluzione dei conflitti sulla Blackboard: Progettare guardrail simbolici per impedire all'LLM di scrivere configurazioni corrotte nello stato JSONB.
- Prompt Tuning Multi-Modello: Sviluppare configurazioni di sistema dinamiche su DB per specifiche architetture locali (es. ottimizzare l'aderenza ai contratti per DeepSeek-R1 vs Llama-3).

---

Consulta le nostre [Linee Guida](CONTRIBUTING.md) per i Collaboratori o apri una Issue per unirti al dibattito architetturale.