Sull'architettura pre/post, però, c'è un punto che vale la pena chiarire prima di scrivere codice, perché tocca un fraintendimento abbastanza comune su come funziona MCP dentro LiteLLM — e se lo risolvi ora ti risparmi una ristrutturazione dopo.

Lascia che verifichi il meccanismo esatto che ti serve lato LiteLLM prima di darti indicazioni precise.Bravo per l'auto-ironia, ma in realtà l'architettura regge — c'è però un punto strutturale da sistemare prima di partire, perché tocca esattamente il meccanismo con cui vuoi collegare Thalamus a LiteLLM.

**Il problema: quello che descrivi non è un flusso MCP, è un flusso da Guardrail/Hook**

MCP funziona per *tool calling*: è l'LLM (o l'agente) a decidere, a runtime, se e quando chiamare un tool. È un meccanismo **opzionale e a discrezione del modello**. Quello che descrivi tu — "prima di ogni inferenza ripulisco deterministicamente il contesto, poi invoco un LLM helper per risolvere dominio/entità, passo il contesto pulito all'inferenza principale, poi al termine aggiorno la tabella di stato" — è invece un flusso **obbligatorio e automatico, agganciato al ciclo di vita della richiesta stessa**, non alla discrezione del modello principale. Nessun modello "sceglie" di chiamare Thalamus per pulirsi il contesto da solo prima di rispondere: deve succedere sempre, prima che il modello veda anche solo il primo token.

Verificando la documentazione attuale, LiteLLM ha esattamente il meccanismo giusto per questo, e non è MCP: è il sistema di **Custom Guardrail / Call Hooks**.

```python
from litellm.integrations.custom_guardrail import CustomGuardrail

class ThalamusGuardrail(CustomGuardrail):

    async def async_pre_call_hook(self, user_api_key_dict, cache, data, call_type):
        """
        Gira PRIMA che la richiesta arrivi al modello.
        - estrae session_id/context_key da data["metadata"]
        - chiama Thalamus (deterministico + LLM helper + Postgres/Qdrant)
        - riscrive data["messages"] con il contesto ripulito
        """
        session_id = data.get("metadata", {}).get("session_id")
        cleaned_context = await thalamus_client.sanitize_and_enrich(
            session_id=session_id,
            messages=data["messages"]
        )
        data["messages"] = cleaned_context
        return data

    async def async_post_call_success_hook(self, data, user_api_key_dict, response):
        """
        Gira DOPO la risposta del modello principale.
        - aggiorna state_blackboard, chat_logs, gravity_score
        """
        session_id = data.get("metadata", {}).get("session_id")
        await thalamus_client.update_state(session_id=session_id, response=response)
        return response
```

E nel `config.yaml` di LiteLLM:
```yaml
guardrails:
  - guardrail_name: "thalamus"
    litellm_params:
      guardrail: thalamus_guardrail.ThalamusGuardrail
      mode: ["pre_call", "post_call"]
```

Questo è deterministico, gira ad ogni singola richiesta che passa da LiteLLM, e non dipende dal fatto che il modello "decida" di chiamare un tool.

**Conseguenza pratica: dividi Thalamus in due superfici distinte**

1. **Guardrail/hook** (come sopra) — per il ciclo automatico "sgrassa → arricchisci → inferisci → aggiorna stato". Questa è la parte che hai descritto, e vive qui, non nell'endpoint MCP.
2. **Server MCP vero e proprio** — resta utile, ma per azioni *esplicite* che un agente (Claude Code, l'agente in VS Code, ecc.) può voler invocare deliberatamente e in modo visibile: es. `thalamus_inspect_state(context_key)`, `thalamus_force_context_switch(session_id, context_key)`, `thalamus_query_contracts(...)`. Cose che l'utente/agente vuole controllare a vista, non nascoste in un pre-hook.

Il codice applicativo di Thalamus (accesso a Postgres + Qdrant + LLM helper) può benissimo essere condiviso tra le due superfici — è la stessa libreria Python richiamata sia dal guardrail (in-process o via una chiamata HTTP interna a un microservizio Thalamus separato) sia dai tool MCP. La differenza è solo *chi* la invoca e *quando*.

**Due cose a cui pensare per il pre_call_hook, prima di implementarlo:**

- **Propagazione di `session_id`**: il client (VS Code/OpenWebUI) deve mandare il proprio `session_id` a LiteLLM in un campo che il tuo hook possa leggere — tipicamente `metadata` nel body della richiesta, o un header custom. Va deciso e documentato lato client prima, altrimenti il pre_call_hook non sa a quale riga di `sessions`/`contexts` agganciarsi.
- **Latenza e resilienza**: il pre_call_hook è **sincrono rispetto alla richiesta principale** — se Thalamus è lento (query Postgres + ricerca Qdrant + una chiamata a un LLM helper) o non risponde, blocchi *tutte* le inferenze che passano da quella LiteLLM. Ti conviene mettere timeout aggressivi e una policy di fallback esplicita ("se Thalamus non risponde in Xms, passo il contesto grezzo senza sgrassarlo" invece di bloccare la richiesta) — altrimenti Thalamus diventa un single point of failure per l'intero gateway.

Se vuoi, il prossimo pezzo naturale da disegnare è proprio il contratto tra il pre_call_hook e il servizio Thalamus (HTTP interno, o import diretto se stesso processo) — così definisci l'interfaccia una volta e non la ritocchi più.