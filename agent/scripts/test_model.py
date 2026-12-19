"""Opt-in Bedrock probe. Run with python -m scripts.test_model from agent/."""

import asyncio
import re

from botocore.exceptions import ClientError
from pydantic import BaseModel
from strands import Agent, tool

from app.config import Settings
from app.model_provider import create_model


class Probe(BaseModel):
    venue_id: str


async def main():
    try:
        settings = Settings(use_mock_model=False)
    except ValueError:
        raise SystemExit("Set AWS_REGION and BEDROCK_MODEL_ID to run the Bedrock probe")

    calls = []

    @tool
    def confirmed_venue() -> str:
        """Fetch the confirmed venue identifier."""
        calls.append("probe_venue")
        return calls[-1]

    try:
        async with asyncio.timeout(settings.agent_timeout_seconds):
            agent = Agent(
                model=create_model(settings), tools=[confirmed_venue], callback_handler=None
            )
            result = await agent.invoke_async(
                "Call confirmed_venue and return its exact identifier.",
                structured_output_model=Probe,
            )
            if not calls or result.structured_output != Probe(venue_id=calls[-1]):
                raise RuntimeError("Tool or structured output verification failed")
    except Exception as exc:  # noqa: BLE001 - Report the provider error at the CLI boundary.
        cause = exc
        seen = set()
        while id(cause) not in seen:
            seen.add(id(cause))
            if isinstance(cause, ClientError):
                error = cause.response.get("Error", {})
                code = error.get("Code", "Unknown")
                message = error.get("Message", "")
                message = re.sub(r"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b", "[redacted]", message)
                message = re.sub(r"arn:[^\s,]+", "[redacted ARN]", message)
                raise SystemExit(f"Bedrock probe failed ({code}): {message[:500]}") from None
            next_cause = cause.__cause__ or cause.__context__
            if next_cause is None:
                break
            cause = next_cause
        raise SystemExit(f"Bedrock probe failed ({type(cause).__name__})") from None

    print("Bedrock tool and structured output verified")


if __name__ == "__main__":
    asyncio.run(main())
