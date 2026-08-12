Client (es. playground)
  │
  │  POST /chat/completions
  │  metadata: { session_id, message_id }
  │  messages: [...]
  ▼
LiteLLM (guardrail pre_call)
  │
  │  POST http://thalamus:8000/precall
  │  { session_id, message_id, messages }
  ▼
Thalamus API
  ├─ 1. Controlla idempotenza (message_id già in chat_logs?)
  ├─ 2. Carica regole regex da system_config
  ├─ 3. Carica state_blackboard del context legato alla session
  ├─ 4. Sgrassa i messaggi + inietta la blackboard
  └─ Restituisce i messaggi puliti a LiteLLM
  ▼
LiteLLM → modello AI (con messaggi sgrassati)
  │
  │  risposta del modello
  ▼
LiteLLM (guardrail post_call)
  │
  │  POST http://thalamus:8000/postcall
  │  { session_id, message_id, content }
  ▼
Thalamus API → salva in chat_logs, aggiorna state_blackboard