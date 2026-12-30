"""Who writes the report text: the standard wording, or Claude on top of it.

AI writing is prepared but off. It only runs when AI_WRITING is "on" and
ANTHROPIC_API_KEY is set. With a key alone, nothing is sent and nothing costs.
"""

import json
import logging
import os
import time

from .reports.base import ReportError, Writer

log = logging.getLogger(__name__)

# The cheapest current Claude model, because cost per report must stay low.
DEFAULT_MODEL = "claude-haiku-5-5"

# Covers the model's thinking and about 2,500 words. It also caps the cost.
MAX_TOKENS = 12000
# A buyer is waiting. After this time the report gets its standard wording.
TIMEOUT_SECONDS = 75
RETRY_SECONDS = 2


class ClaudeWriter:
    is_sample = False

    def __init__(self, api_key: str, model: str = DEFAULT_MODEL, client=None):
        if client is None:
            import anthropic

            client = anthropic.Anthropic(
                # The library's own retries can wait as long as the server
                # asks, and a buyer is watching. _send retries instead.
                api_key=api_key, timeout=TIMEOUT_SECONDS, max_retries=0
            )
        self.name = model
        self._client = client

    def _send(self, **request):
        """One request, repeated once after a passing problem.

        A timeout is not repeated: the buyer has waited long enough by then.
        """
        import anthropic

        try:
            return self._client.messages.create(**request)
        except anthropic.APITimeoutError:
            raise
        except anthropic.APIConnectionError:
            pass
        except anthropic.APIStatusError as error:
            if error.status_code != 429 and error.status_code < 500:
                raise
        time.sleep(RETRY_SECONDS)
        return self._client.messages.create(**request)

    def write(
        self, system: str, brief: dict, note: str | None, schema: dict
    ) -> dict:
        """Takes the instructions, the drafts and the wanted JSON schema.

        Gives {section id: text}. Raises ReportError if the service fails.
        create_report in reports/base.py catches it and goes on without AI.
        """
        import anthropic

        content = json.dumps(brief, ensure_ascii=False)
        if note:
            content += (
                "\n\nAn earlier draft was rejected for these reasons. Avoid "
                f"them: {note}"
            )
        try:
            response = self._send(
                model=self.name,
                max_tokens=MAX_TOKENS,
                system=system,
                messages=[{"role": "user", "content": content}],
                output_config={
                    "effort": "low",
                    "format": {"type": "json_schema", "schema": schema},
                },
            )
        except anthropic.APIStatusError as error:
            log.error("Claude API error %s: %s", error.status_code, error.message)
            raise ReportError("The text service returned an error") from error
        except anthropic.APIConnectionError as error:
            log.error("Claude API could not be reached: %s", error)
            raise ReportError("The text service could not be reached") from error

        log.info(
            "Report tokens: %s in, %s out",
            response.usage.input_tokens, response.usage.output_tokens,
        )
        if response.stop_reason != "end_turn":
            raise ReportError(f"The text stopped early: {response.stop_reason}")
        text = "".join(b.text for b in response.content if b.type == "text")
        try:
            return json.loads(text)
        except json.JSONDecodeError as error:
            raise ReportError("The text was not valid JSON") from error


class SampleWriter:
    """Stands for "no AI". Used as long as AI writing is off.

    create_report does not call it, because the drafts are the report then.
    Tests use write as an AI that gives every draft back unchanged.
    """

    name = "sample"
    is_sample = True

    def write(
        self, system: str, brief: dict, note: str | None, schema: dict
    ) -> dict:
        """Takes the brief. Gives {section id: draft}."""
        answer = {}
        for section_id, request in brief["sections"].items():
            answer[section_id] = request["draft"]
        return answer


def writer_from_environment() -> Writer:
    """Gives Claude if AI writing is on, otherwise the standard wording.

    It takes two settings on purpose: AI_WRITING=on and ANTHROPIC_API_KEY. A
    key that is set for another reason must not start to cost money.
    """
    switch = os.environ.get("AI_WRITING", "").strip().lower()
    if switch != "on":
        return SampleWriter()
    key = os.environ.get("ANTHROPIC_API_KEY", "").strip()
    if not key:
        log.warning("AI_WRITING is on, but ANTHROPIC_API_KEY is missing")
        return SampleWriter()
    model = os.environ.get("VAMA_MODEL", "").strip() or DEFAULT_MODEL
    return ClaudeWriter(key, model)
