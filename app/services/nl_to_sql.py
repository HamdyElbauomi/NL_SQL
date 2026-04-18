import re
import httpx
from app.config import settings
from app.core.prompts import NL_TO_SQL_SYSTEM
from app.core.exceptions import LLMError


class NLToSQLResult:
    def __init__(self, sql: str, explanation: str, is_readonly: bool):
        self.sql = sql
        self.explanation = explanation
        self.is_readonly = is_readonly


class NLToSQLService:

    async def generate(self, nl_input: str, schema: str) -> NLToSQLResult:
        system_prompt = NL_TO_SQL_SYSTEM.format(
            max_rows=settings.max_preview_rows,
            schema=schema,
        )
        full_prompt = f"{system_prompt}\n\nUser request: {nl_input}"

        try:
            async with httpx.AsyncClient(timeout=30) as client:
                response = await client.post(
                    "https://integrate.api.nvidia.com/v1/chat/completions",
                    headers={
                        "Authorization": f"Bearer {settings.nvidia_api_key}",
                        "Content-Type": "application/json",
                    },
                    json={
                        "model": "meta/llama-3.1-70b-instruct",
                        "messages": [{"role": "user", "content": full_prompt}],
                        "max_tokens": 1024,
                        "temperature": 0.1,
                    },
                )
                response.raise_for_status()
        except httpx.TimeoutException:
            raise LLMError("LLM request timed out. Please try again.")
        except httpx.HTTPStatusError as e:
            raise LLMError(f"LLM API error: {e.response.status_code} — {e.response.text[:200]}")

        raw = response.json()["choices"][0]["message"]["content"]
        return self._parse_response(raw)

    def _parse_response(self, text: str) -> NLToSQLResult:
        # Strip markdown fences
        text = re.sub(r"```sql", "", text, flags=re.IGNORECASE)
        text = re.sub(r"```", "", text)

        # Strip ANSI escape codes (e.g. [4m ... [0m from some models)
        text = re.sub(r'\x1b\[[0-9;]*m', '', text)
        text = re.sub(r'\[[0-9]+m', '', text)

        # Normalise line endings
        text = text.replace('\r\n', '\n').strip()

        # Extract SQL: everything between "SQL:" and the next keyword on a new line
        sql_match = re.search(
            r'^SQL:\s*(.+?)(?=\n(?:EXPLANATION|READONLY):|\Z)',
            text, re.MULTILINE | re.DOTALL
        )
        exp_match = re.search(
            r'^EXPLANATION:\s*(.+?)(?=\n(?:SQL|READONLY):|\Z)',
            text, re.MULTILINE | re.DOTALL
        )
        ro_match = re.search(
            r'^READONLY:\s*(true|false)',
            text, re.MULTILINE | re.IGNORECASE
        )

        if not sql_match:
            raise LLMError(
                "The AI returned an unexpected format. Please rephrase your question."
            )

        sql = sql_match.group(1).strip()
        # Remove any trailing explanation text that leaked onto the SQL line
        # If the SQL line contains EXPLANATION keyword, cut it off there
        sql = re.split(r'\s+EXPLANATION\b', sql, flags=re.IGNORECASE)[0].strip()
        # Remove trailing semicolons (causes issues with some DB drivers)
        sql = sql.rstrip(';').strip()

        explanation = exp_match.group(1).strip() if exp_match else "No explanation provided."
        is_readonly  = ro_match.group(1).lower() == "true" if ro_match else True

        return NLToSQLResult(sql=sql, explanation=explanation, is_readonly=is_readonly)