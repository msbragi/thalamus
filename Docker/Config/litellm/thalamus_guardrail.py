"""ThalamusGuardrail: collega LiteLLM alla pipeline di sgrassaggio/stato di Thalamus.

Sostituisce la precedente registrazione MCP: qui il ciclo pre/post inferenza è
obbligatorio e automatico ad ogni richiesta (Custom Guardrail / Call Hook),
non a discrezione del modello.

Mount: questo file vive nella stessa cartella di config.yaml
(Docker/Config/litellm/), montata su /app/config nel container LiteLLM.
"""

import os
from typing import Literal, Optional, Union

import httpx
from litellm._logging import verbose_proxy_logger
from litellm.caching.caching import DualCache
from litellm.integrations.custom_guardrail import CustomGuardrail
from litellm.proxy._types import UserAPIKeyAuth

THALAMUS_URL = os.environ.get("THALAMUS_URL", "http://thalamus:8000")
THALAMUS_TIMEOUT_SECONDS = float(os.environ.get("THALAMUS_TIMEOUT_SECONDS", "3"))


class ThalamusGuardrail(CustomGuardrail):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._client = httpx.AsyncClient(base_url=THALAMUS_URL, timeout=THALAMUS_TIMEOUT_SECONDS)

    async def async_pre_call_hook(
        self,
        user_api_key_dict: UserAPIKeyAuth,
        cache: DualCache,
        data: dict,
        call_type: Optional[Literal[
            "completion", "text_completion", "embeddings", "image_generation",
            "moderation", "audio_transcription", "pass_through_endpoint", "rerank",
        ]],
    ) -> Union[Exception, str, dict, None]:
        """Gira PRIMA della chiamata al modello: sgrassa e arricchisce i messaggi."""
        metadata = data.get("metadata") or {}
        # Fallback: request metadata → API key metadata → key alias
        session_id = (
            metadata.get("session_id")
            or (user_api_key_dict.metadata or {}).get("session_id")
            or user_api_key_dict.key_alias
        )
        if not session_id:
            verbose_proxy_logger.warning(
                "Thalamus: session_id assente in metadata e nella chiave API, richiesta passata senza sgrassaggio"
            )
            return data
        if "metadata" not in data or data["metadata"] is None:
            data["metadata"] = {}
        data["metadata"]["session_id"] = session_id

        try:
            response = await self._client.post(
                "/precall",
                json={
                    "session_id": session_id,
                    "message_id": metadata.get("message_id"),
                    "messages": data.get("messages", []),
                },
            )
            response.raise_for_status()
            result = response.json()
        except httpx.HTTPError as exc:
            # Fallback esplicito: se Thalamus è lento o giù, passa il contesto
            # grezzo invece di bloccare l'inferenza (evita single point of failure).
            verbose_proxy_logger.warning(
                "Thalamus precall non disponibile (%s): fallback su messaggi originali", exc
            )
            return data

        data["messages"] = result.get("messages") or data.get("messages")
        data["metadata"]["thalamus_context_key"] = result.get("context_key")
        return data

    async def async_post_call_success_hook(
        self,
        data: dict,
        user_api_key_dict: UserAPIKeyAuth,
        response,
    ):
        """Gira DOPO la risposta del modello: aggiorna stato e chat_logs."""
        metadata = data.get("metadata") or {}
        session_id = metadata.get("session_id")
        message_id = metadata.get("message_id")
        if not session_id or not message_id:
            return response

        content = self._extract_response_text(response)
        if content is None:
            return response

        try:
            await self._client.post(
                "/postcall",
                json={"session_id": session_id, "message_id": message_id, "content": content},
            )
        except httpx.HTTPError as exc:
            verbose_proxy_logger.warning(
                "Thalamus postcall non disponibile (%s): stato non aggiornato per message_id=%s",
                exc,
                message_id,
            )

        return response

    @staticmethod
    def _extract_response_text(response) -> Optional[str]:
        try:
            return response.choices[0].message.content
        except (AttributeError, IndexError, KeyError):
            return None
