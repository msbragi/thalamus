"""Logica applicativa condivisa di Thalamus: idempotenza, sgrassaggio, blackboard, log.

Richiamata dagli endpoint HTTP in main.py, a loro volta invocati dal
ThalamusGuardrail (Docker/Config/litellm/thalamus_guardrail.py) tramite gli
hook pre_call/post_call di LiteLLM.
"""

import json
import re

from config import settings
from db import postgres
from db import qdrant as qdrant_db

SCHEMA = settings.thalamus_db_schema

# Estrae il blocco strutturato di aggiornamento dalla risposta LLM
THALAMUS_UPDATE_RE = re.compile(r"<thalamus_update>\s*(.*?)\s*</thalamus_update>", re.DOTALL)

# Fallback usato quando le chiavi non sono presenti in system_config
_DEFAULT_SYSTEM_TEMPLATE = (
    "You are a precise technical assistant. "
    "Answer strictly based on the project state below; do not make assumptions.\n"
    "Current task: {current_task}\n"
    "Active contracts: {active_contracts}\n"
    "Existing components: {existing_components}\n"
    "DB schema: {db_schema}"
)
_DEFAULT_UPDATE_INSTRUCTION = (
    "MANDATORY RULE: after your answer, always end your response with a <thalamus_update> block.\n"
    "If you recorded new architectural facts (new components, contracts, changed tasks):\n"
    "<thalamus_update>{\"existing_components\": [\"new/file.py\"]}</thalamus_update>\n"
    "If there is nothing new to record:\n"
    "<thalamus_update>{}</thalamus_update>\n"
    "The block must always be present and always at the very end of your response."
)


async def check_idempotency(message_id: str) -> dict:
    """Verifica se un message_id è già stato processato."""
    pool = postgres.get_pool()
    row = await pool.fetchrow(
        f"SELECT role, content FROM {SCHEMA}.chat_logs WHERE message_id = $1",
        message_id,
    )
    if row:
        return {"exists": True, "role": row["role"], "content": row["content"]}
    return {"exists": False}


async def get_context_for_session(session_id: str) -> dict:
    """Risolve il contesto attivo (state_blackboard) collegato a una sessione."""
    pool = postgres.get_pool()
    row = await pool.fetchrow(
        f"SELECT c.context_key, c.context_name, c.state_blackboard "
        f"FROM {SCHEMA}.sessions s "
        f"JOIN {SCHEMA}.contexts c ON c.id = s.context_id "
        f"WHERE s.session_id = $1 AND c.is_active = true",
        session_id,
    )
    if not row:
        return {"found": False}
    return {
        "found": True,
        "context_key": row["context_key"],
        "context_name": row["context_name"],
        "state_blackboard": json.loads(row["state_blackboard"])
        if isinstance(row["state_blackboard"], str)
        else row["state_blackboard"],
    }


async def get_sanitize_rules() -> list[dict]:
    """Carica le regole di sgrassaggio deterministico da system_config."""
    pool = postgres.get_pool()
    row = await pool.fetchrow(
        f"SELECT value FROM {SCHEMA}.system_config WHERE key = 'sanitize_rules'"
    )
    if not row:
        return []
    value = row["value"]
    return json.loads(value) if isinstance(value, str) else value


def apply_sanitize_rules(text: str, rules: list[dict]) -> str:
    """Applica in sequenza le regex di sgrassaggio caricate da system_config."""
    for rule in rules:
        pattern = rule.get("pattern")
        if not pattern:
            continue
        text = re.sub(pattern, rule.get("replacement", ""), text, flags=re.DOTALL)
    return text


async def get_system_config_value(key: str):
    """Legge un singolo valore da system_config; restituisce None se assente."""
    pool = postgres.get_pool()
    row = await pool.fetchrow(
        f"SELECT value FROM {SCHEMA}.system_config WHERE key = $1", key
    )
    if not row:
        return None
    value = row["value"]
    return json.loads(value) if isinstance(value, str) else value


def _fill_template(template: str, blackboard: dict) -> str:
    """Sostituisce i placeholder {chiave} con i valori della blackboard."""
    def _replace(m):
        val = blackboard.get(m.group(1), "")
        return json.dumps(val, ensure_ascii=False) if not isinstance(val, str) else val
    return re.sub(r"\{(\w+)\}", _replace, template)


async def sanitize_and_enrich(session_id: str, messages: list[dict]) -> dict:
    """Pipeline pre_call: ricostruzione del prompt da blackboard + ultimi N turni."""
    context = await get_context_for_session(session_id)
    max_turns = int((await get_system_config_value("max_history_turns")) or 10)
    template = (await get_system_config_value("system_prompt_template")) or _DEFAULT_SYSTEM_TEMPLATE
    update_instr = (await get_system_config_value("thalamus_update_instruction")) or _DEFAULT_UPDATE_INSTRUCTION

    # Scarta tutti i system message del client; mantieni solo la conversazione reale
    history = [m for m in messages if m.get("role") in ("user", "assistant")]
    history = history[-(max_turns * 2):]

    cleaned = []
    if context.get("found"):
        blackboard = context["state_blackboard"]
        # blackboard prima per dare contesto; istruzione update in coda ma esplicita
        system_content = _fill_template(template, blackboard) + "\n\n" + update_instr
        cleaned.append({"role": "system", "content": system_content})

    cleaned.extend(history)
    return {"messages": cleaned, "context_key": context.get("context_key")}


async def update_blackboard(context_key: str, patch: dict) -> dict:
    """Aggiorna la state_blackboard: union senza duplicati per array, overwrite per scalari."""
    pool = postgres.get_pool()
    row = await pool.fetchrow(
        f"SELECT state_blackboard FROM {SCHEMA}.contexts WHERE context_key = $1",
        context_key,
    )
    if not row:
        return {"updated": False, "reason": "context_key not found or inactive"}

    current = json.loads(row["state_blackboard"]) if isinstance(row["state_blackboard"], str) else dict(row["state_blackboard"])

    for key, new_val in patch.items():
        old_val = current.get(key)
        if isinstance(old_val, list) and isinstance(new_val, list):
            # union preservando l'ordine: vecchi elementi + nuovi non già presenti
            current[key] = old_val + [v for v in new_val if v not in old_val]
        else:
            current[key] = new_val

    updated_row = await pool.fetchrow(
        f"UPDATE {SCHEMA}.contexts "
        f"SET state_blackboard = $2::jsonb "
        f"WHERE context_key = $1 "
        f"RETURNING state_blackboard",
        context_key,
        json.dumps(current, ensure_ascii=False),
    )
    return {"updated": True, "state_blackboard": updated_row["state_blackboard"]}


async def log_interaction(
    message_id: str,
    session_id: str,
    role: str,
    content: str,
    topic_tag: str | None = None,
    gravity_score: float = 1.0,
    token_count: int | None = None,
) -> dict:
    """Salva un turno in chat_logs. Idempotente: ignora duplicati su message_id."""
    pool = postgres.get_pool()
    result = await pool.fetchrow(
        f"INSERT INTO {SCHEMA}.chat_logs "
        f"(message_id, session_id, role, content, topic_tag, gravity_score, token_count) "
        f"VALUES ($1, $2, $3, $4, $5, $6, $7) "
        f"ON CONFLICT (message_id) DO NOTHING "
        f"RETURNING message_id",
        message_id,
        session_id,
        role,
        content,
        topic_tag,
        gravity_score,
        token_count,
    )
    return {"logged": result is not None, "message_id": message_id}


async def update_state(session_id: str, message_id: str, response_content: str) -> dict:
    """Pipeline post_call: estrae <thalamus_update>, aggiorna blackboard, logga turno pulito."""
    context = await get_context_for_session(session_id)
    clean_content = response_content

    match = THALAMUS_UPDATE_RE.search(response_content)
    if match and context.get("found"):
        clean_content = THALAMUS_UPDATE_RE.sub("", response_content).strip()
        try:
            patch = json.loads(match.group(1))
            await update_blackboard(context["context_key"], patch)
        except (json.JSONDecodeError, Exception):
            pass  # blocco malformato: ignorato silenziosamente

    return await log_interaction(
        message_id=message_id,
        session_id=session_id,
        role="assistant",
        content=clean_content,
    )


async def search_memory(collection: str, query_text: str, limit: int = 5) -> list[dict]:
    """Ricerca semantica sulla memoria episodica in Qdrant (riservata a usi futuri)."""
    client = qdrant_db.get_client()
    results = await client.query_points(
        collection_name=collection,
        query=query_text,
        limit=limit,
    )
    return [
        {"id": str(p.id), "score": p.score, "payload": p.payload}
        for p in results.points
    ]
