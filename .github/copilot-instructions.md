# Strategia Operativa: Progetto Talamo
**Obiettivo:** Ottimizzazione del contesto LLM tramite sgrassaggio deterministico e persistenza dello stato (Blackboard).

## 1. Architettura di Sistema (Docker Stack)
Il sistema deve essere distribuito come un unico ecosistema `docker-compose` composto da:
*   **Gateway:** LiteLLM (Standardizzazione API e Caching).
*   **Database:** Postgres (Schema `thalamus_schema` per Log e Blackboard).
*   **Vector Store:** Qdrant (Memoria episodica/RAG).
*   **Core Agent:** Microservizio (Python/Go) che agisce tramite Hook di LiteLLM.
*   **Dashboard:** UI statica (Nginx) per check-up e gestione regole.

## 2. Lo "Sgrassatore" (Pre-Hook Pipeline)
Prima dell'inferenza, l'Agente deve processare il payload (spesso >160KB di rumore XML/Provider):
1.  **Idempotenza:** Verifica il `message_id` (PK del client) nella tabella `chat_logs`. Se presente, restituisce la risposta archiviata.
2.  **Sgrassaggio Meccanico:** Applica Regex deterministiche (caricate da `system_config`) per rimuovere tag come `<instructions>`, `<skills>`, e boilerplate inutile.
3.  **Iniezione di Stato:** Recupera la `state_blackboard` dalla tabella `contexts` (campo JSONB) e la inietta nel prompt per fornire all'LLM solo i "fatti certi" e i contratti attivi.

## 3. La Lavagna di Stato (Post-Hook Pipeline)
Dopo la risposta dell'LLM, l'Agente esegue il ciclo di apprendimento:
1.  **Estrazione Contratti:** Analizza la risposta per identificare nuovi fatti architettonici (es. nuovi componenti, modifiche allo schema DB).
2.  **Update Blackboard:** Aggiorna il campo `state_blackboard` nella tabella `contexts`.
3.  **Logging & Gravity:** Salva il turno in `chat_logs` con un `gravity_score` iniziale per la gestione della memoria episodica futura.

## 4. Schema Dati (Riferimento SQL)
L'agente deve attenersi rigorosamente allo schema `thalamus_schema`:
*   **`contexts`**: Il cuore. Gestisce `context_key` e la `state_blackboard` JSONB (active_contracts, db_schema, etc.).
*   **`sessions`**: Collega i vari client (VS Code, OpenWebUI) ai contesti specifici.
*   **`chat_logs`**: Garantisce l'idempotenza tramite `message_id` e gestisce il decadimento dell'informazione (`gravity_score`).
*   **`system_config`**: Memorizza le regole di sgrassaggio e il routing in formato JSONB, rendendo il sistema agnostico rispetto ai cambiamenti dei provider.

## 5. Vincoli Tecnici e Pragmatici
*   **Agnosticismo:** Il Core Agent deve essere indipendente dal modello utilizzato; la logica di sgrassaggio risiede nel DB, non nel codice.
*   **Performance:** Il microservizio deve minimizzare l'overhead; la "polpa" informativa deve arrivare all'LLM nel minor tempo possibile.
*   **Integrità:** Ogni aggiornamento ai timestamp di `contexts` e `sessions` è gestito automaticamente da trigger database (`trg_update_contexts`, `trg_update_sessions`).

---
