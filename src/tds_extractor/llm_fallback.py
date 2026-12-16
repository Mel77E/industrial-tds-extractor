"""Field-level LLM fallback clients (offline deterministic mock + OpenAI-compatible HTTP client)."""

from __future__ import annotations

import json
import os
import re
from typing import Any, Protocol
import httpx


class LLMFallbackClient(Protocol):
    """Interface for extracting only missing fields from datasheet text."""

    def extract_missing_fields(
        self,
        text: str,
        missing_fields: list[str],
        language: str,
    ) -> dict[str, Any]:
        """Return a mapping containing only the requested ``missing_fields``."""


class MockLLMClient:
    """Offline mock simulating structured-output LLM extraction for narrative EN/DE prose.

    Allows reproducible local testing and benchmarking without external API keys.
    """

    def extract_missing_fields(
        self,
        text: str,
        missing_fields: list[str],
        language: str,
    ) -> dict[str, Any]:
        result: dict[str, Any] = {}

        for field in missing_fields:
            if field == "density_g_cm3":
                match = re.search(
                    r"(?:specific\s+gravity|Masse\s+pro\s+Volumen)[^\d]*([0-9]+(?:[.,][0-9]+)?)\s*g/cm3",
                    text,
                    re.IGNORECASE,
                )
                if match:
                    result[field] = float(match.group(1).replace(",", "."))

            elif field == "voc_g_l":
                match = re.search(
                    r"(?:Volatile\s+emissions|fl(?:ue|ü)chtigen\s+organischen\s+Anteile)[^\d]*([0-9]+(?:[.,][0-9]+)?)\s*g/L",
                    text,
                    re.IGNORECASE,
                )
                if match:
                    result[field] = float(match.group(1).replace(",", "."))

            elif field == "solids_content_pct":
                match = re.search(
                    r"(?:non-volatile\s+solids|nichtfl(?:ue|ü)chtige\s+Anteil)[^\d]*([0-9]+(?:[.,][0-9]+)?)\s*%",
                    text,
                    re.IGNORECASE,
                )
                if match:
                    result[field] = float(match.group(1).replace(",", "."))

            elif field == "shelf_life_months":
                match = re.search(
                    r"(?:usable\s+for\s+up\s+to|bis\s+zu)\s*([0-9]+)\s*(?:months?|Monate?)",
                    text,
                    re.IGNORECASE,
                )
                if match:
                    result[field] = int(match.group(1))

            elif field == "reach_compliant":
                if re.search(
                    r"fully\s+meets\s+EU\s+REACH|erf(?:ue|ü)llt\s+alle\s+Anforderungen\s+der\s+EU-REACH",
                    text,
                    re.IGNORECASE,
                ):
                    result[field] = True
                elif re.search(
                    r"requires\s+REACH\s+exemption|REACH-Ausnahmepr(?:ue|ü)fung",
                    text,
                    re.IGNORECASE,
                ):
                    result[field] = False

            elif field == "cas_number":
                match = re.search(r"\b(\d{2,7}-\d{2}-\d)\b", text)
                if match:
                    result[field] = match.group(1)

        return result


class OpenAICompatibleLLMClient:
    """Minimal HTTP client for OpenAI-compatible chat completions (OpenAI, Ollama, vLLM, Azure)."""

    def __init__(
        self,
        api_url: str | None = None,
        api_key: str | None = None,
        model: str | None = None,
        timeout_seconds: float = 30.0,
    ) -> None:
        self.api_url = (
            api_url or os.getenv("LLM_API_URL", "https://api.openai.com/v1/chat/completions")
        ).strip()
        self.api_key = (api_key or os.getenv("LLM_API_KEY", "")).strip()
        self.model = (model or os.getenv("LLM_MODEL", "gpt-4o-mini")).strip()
        self.timeout_seconds = timeout_seconds

    def extract_missing_fields(
        self,
        text: str,
        missing_fields: list[str],
        language: str,
    ) -> dict[str, Any]:
        if not self.api_key:
            raise RuntimeError(
                "LLM_API_KEY is required when using OpenAICompatibleLLMClient. "
                "Set LLM_API_KEY or use MockLLMClient for offline execution."
            )

        system_prompt = (
            "You are a precision technical datasheet parser. "
            "Extract ONLY the requested fields from the provided industrial datasheet text. "
            "Return a valid JSON object containing strictly the requested keys. "
            "Use numeric types (float/int) with dot decimals and boolean for reach_compliant."
        )
        user_prompt = (
            f"Document language: {language}\n"
            f"Requested fields: {json.dumps(missing_fields)}\n\n"
            f"Datasheet text:\n{text}"
        )

        response = httpx.post(
            self.api_url,
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            json={
                "model": self.model,
                "temperature": 0.0,
                "response_format": {"type": "json_object"},
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
            },
            timeout=self.timeout_seconds,
        )
        response.raise_for_status()
        content = response.json()["choices"][0]["message"]["content"]
        parsed = json.loads(content)
        return {k: parsed[k] for k in missing_fields if k in parsed}


def get_default_llm_client() -> LLMFallbackClient:
    """Select live OpenAI-compatible client if configured, otherwise offline MockLLMClient."""
    if os.getenv("TDS_USE_LIVE_LLM", "").lower() in ("1", "true", "yes"):
        return OpenAICompatibleLLMClient()
    return MockLLMClient()