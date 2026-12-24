from app.config import ModelProvider, Settings

GROQ_STRICT_MODELS = {"openai/gpt-oss-20b", "openai/gpt-oss-120b"}


def create_model(settings: Settings, provider: ModelProvider | None = None):
    if (provider or settings.model_provider) == "groq":
        from app.groq_model import GroqModel

        params = {"max_completion_tokens": 1024, "temperature": 0.1, "stream_options": None}
        if settings.groq_model_id in GROQ_STRICT_MODELS:
            params["extra_body"] = {"include_reasoning": False, "reasoning_effort": "low"}
        return GroqModel(
            client_args={
                "api_key": settings.groq_api_key.get_secret_value(),
                "base_url": "https://api.groq.com/openai/v1",
                "timeout": settings.backend_timeout_seconds,
                "max_retries": 0,
            },
            model_id=settings.groq_model_id,
            params=params,
        )

    from botocore.config import Config
    from strands.models import BedrockModel

    return BedrockModel(
        model_id=settings.bedrock_model_id,
        region_name=settings.aws_region,
        temperature=0.1,
        max_tokens=2048,
        boto_client_config=Config(
            connect_timeout=settings.backend_timeout_seconds,
            read_timeout=settings.agent_timeout_seconds,
            retries={"total_max_attempts": 1},
        ),
    )
