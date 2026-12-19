from app.config import Settings


def create_model(settings: Settings):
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
