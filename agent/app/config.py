from typing import Literal

from pydantic import HttpUrl, PositiveFloat, PositiveInt, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

ModelProvider = Literal["bedrock", "groq"]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore", hide_input_in_errors=True)

    app_env: str = "development"
    backend_base_url: HttpUrl = HttpUrl("http://localhost:8000/api/v1")
    aws_region: str = ""
    bedrock_model_id: str = ""
    model_provider: ModelProvider = "bedrock"
    fallback_model_provider: ModelProvider | None = None
    groq_model_id: str = "openai/gpt-oss-20b"
    groq_api_key: SecretStr = SecretStr("")
    use_mock_backend: bool = True
    use_mock_model: bool = True
    enable_optimizer: bool = False
    max_plan_attempts: PositiveInt = 3
    max_tool_calls: PositiveInt = 12
    max_model_calls: PositiveInt = 12
    agent_timeout_seconds: PositiveFloat = 60
    backend_timeout_seconds: PositiveFloat = 8
    max_actions_per_plan: PositiveInt = 5
    log_level: str = "INFO"

    @model_validator(mode="after")
    def validate_modes(self):
        if self.app_env.casefold() == "production" and (
            self.use_mock_backend or self.use_mock_model
        ):
            raise ValueError("Production requires both adapters in real mode")
        if not self.use_mock_model:
            providers = {self.model_provider, self.fallback_model_provider}
            if self.model_provider == self.fallback_model_provider:
                raise ValueError("FALLBACK_MODEL_PROVIDER must differ from MODEL_PROVIDER")
            if "bedrock" in providers and not (
                self.aws_region.strip() and self.bedrock_model_id.strip()
            ):
                raise ValueError("Bedrock requires AWS_REGION and BEDROCK_MODEL_ID")
            if "groq" in providers and not (
                self.groq_model_id.strip() and self.groq_api_key.get_secret_value().strip()
            ):
                raise ValueError("Groq requires GROQ_MODEL_ID and GROQ_API_KEY")
        return self
