import json
import logging
from config import Config

logger = logging.getLogger("datasorter.llm")


class LLMClient:
    def __init__(self):
        self.provider = Config.LLM_PROVIDER
        self.api_key = Config.API_KEY
        self.max_tokens = Config.MAX_TOKENS
        self.temperature = Config.TEMPERATURE

        model_map = {
            "gemini": Config.GEMINI_MODEL,
            "openai": Config.OPENAI_MODEL,
            "anthropic": Config.ANTHROPIC_MODEL,
            "ollama": Config.OLLAMA_MODEL,
        }
        self.model = model_map.get(self.provider, Config.OLLAMA_MODEL)

    def chat(self, system_prompt: str, messages: list) -> str:
        providers = {
            "gemini": self._call_gemini,
            "openai": self._call_openai,
            "anthropic": self._call_anthropic,
            "ollama": self._call_ollama,
        }
        caller = providers.get(self.provider)
        if not caller:
            raise ValueError(f"Unsupported provider: {self.provider}")
        return caller(system_prompt, messages)

    def parse_operation(self, user_input: str, columns: list, clarifications: list) -> dict:
        cols_json = json.dumps(columns)
        system_prompt = (
            "You are a JSON-only API. Return a single valid JSON object. No markdown, no explanation.\n\n"
            f"Available columns: {cols_json}\n\n"
            "Map the user's request to one of these exact JSON formats:\n\n"
            'SORT:    {"type":"sort","params":{"columns":["col1","col2"],"ascending":true},"response":"Sorted by ..."}\n'
            'SEARCH:  {"type":"search","params":{"column":"col","type":"contains","value":"x"},"response":"Searched for ..."}\n'
            'FILTER:  {"type":"filter","params":{"conditions":[{"column":"col","operator":"==","value":"x"}]},"response":"Filtered ..."}\n'
            'SCHEMA:  {"type":"schema","params":{},"response":"Showing schema"}\n'
            'SAMPLE:  {"type":"sample","params":{"n":5},"response":"Showing first 5 rows"}\n'
            'EXPORT:  {"type":"export","params":{},"response":"Ready to export"}\n'
            'INVALID: {"type":"invalid","params":{},"response":"I could not understand that request. Please rephrase."}\n\n'
            "Rules:\n"
            "- Use actual column names from the available columns list\n"
            '- For sort: ascending=true by default, false if "desc" or "descending" is in the request\n'
            '- For search: type is "contains" (default), "exact", "regex", or "range". For range, include min_val and/or max_val\n'
            '- For filter: valid operators are ==, !=, >, <, >=, <=, contains\n'
            '- The "response" field should be a short natural language summary of what was done\n'
            "- If the request is ambiguous or unsupported, return type: invalid"
        )

        result = self.chat(system_prompt, [{"role": "user", "content": user_input}])

        try:
            return self._parse_json(result)
        except Exception:
            logger.error(f"Failed to parse LLM response: {result[:300]}")
            return {
                "type": "invalid",
                "params": {},
                "response": "Could not parse your request. Please use the sidebar buttons or rephrase.",
            }

    def _parse_json(self, text: str) -> dict:
        cleaned = text.strip()

        # Direct parse
        try:
            return json.loads(cleaned)
        except json.JSONDecodeError:
            pass

        # Code block extraction
        if "```" in cleaned:
            for block in cleaned.split("```"):
                block = block.strip()
                if block.startswith("json"):
                    block = block[4:].strip()
                try:
                    return json.loads(block)
                except json.JSONDecodeError:
                    continue

        # Regex: find any JSON object
        import re

        for pattern in [
            r'\{[^}]*"type"[^}]*"params"[^}]*"response"[^}]*\}',
            r'\{[^}]*"type"[^}]*\}',
        ]:
            for match in re.finditer(pattern, cleaned, re.DOTALL):
                try:
                    obj = json.loads(match.group())
                    if "type" in obj:
                        return obj
                except json.JSONDecodeError:
                    continue

        raise ValueError("No valid JSON found in response")

    def _build_prompt(self, system_prompt: str, messages: list) -> str:
        """Build a flat prompt from system prompt + messages for completion-style APIs."""
        parts = [system_prompt]
        for msg in messages:
            role = msg["role"]
            content = msg["content"]
            prefix = "User: " if role == "user" else "Assistant: "
            parts.append(f"{prefix}{content}")
        parts.append("Assistant: ")
        return "\n".join(parts)

    # ── Provider implementations ──────────────────────────────────────

    def _call_ollama(self, system_prompt: str, messages: list) -> str:
        import requests

        full_prompt = self._build_prompt(system_prompt, messages)

        resp = requests.post(
            "http://localhost:11434/api/generate",
            json={
                "model": self.model,
                "prompt": full_prompt,
                "stream": False,
                "options": {
                    "temperature": self.temperature,
                    "num_predict": self.max_tokens,
                },
            },
            timeout=Config.OLLAMA_TIMEOUT,
        )
        resp.raise_for_status()
        return resp.json().get("response", "")

    def _call_gemini(self, system_prompt: str, messages: list) -> str:
        from google import genai

        client = genai.Client(api_key=self.api_key)

        full_prompt = self._build_prompt(system_prompt, messages)
        resp = client.models.generate_content(model=self.model, contents=full_prompt)
        return resp.text

    def _call_openai(self, system_prompt: str, messages: list) -> str:
        from openai import OpenAI

        client = OpenAI(api_key=self.api_key, timeout=Config.CLOUD_TIMEOUT)
        full_messages = [{"role": "system", "content": system_prompt}] + messages

        resp = client.chat.completions.create(
            model=self.model,
            messages=full_messages,
            max_tokens=self.max_tokens,
            temperature=self.temperature,
        )
        return resp.choices[0].message.content

    def _call_anthropic(self, system_prompt: str, messages: list) -> str:
        from anthropic import Anthropic

        client = Anthropic(api_key=self.api_key, timeout=Config.CLOUD_TIMEOUT)

        anthropic_messages = []
        for msg in messages:
            role = "assistant" if msg["role"] == "assistant" else "user"
            anthropic_messages.append({"role": role, "content": msg["content"]})

        resp = client.messages.create(
            model=self.model,
            system=system_prompt,
            messages=anthropic_messages,
            max_tokens=self.max_tokens,
            temperature=self.temperature,
        )
        return resp.content[0].text
