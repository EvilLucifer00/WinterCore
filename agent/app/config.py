from pydantic import HttpUrl, PositiveFloat, PositiveInt, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore", hide_input_in_errors=True)

    app_env: str = "development"
    backend_base_url: HttpUrl = HttpUrl("http://localhost:8000/api/v1")
    aws_region: str = ""
    bedrock_model_id: str = ""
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
        if not self.use_mock_model and not (
            self.aws_region.strip() and self.bedrock_model_id.strip()
        ):
            raise ValueError("Real model mode requires AWS_REGION and BEDROCK_MODEL_ID")
        return self
