from pydantic_settings import BaseSettings, SettingsConfigDict
from functools import lru_cache


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # Database
    database_url: str = "postgresql://upwell:upwell_dev@localhost:5432/upwell"

    # Redis
    redis_url: str = "redis://localhost:6379"

    # Security
    secret_key: str = "dev-secret-key-change-in-production"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 30

    # Anthropic
    anthropic_api_key: str = "sk-ant-placeholder"
    use_mock_claude: bool = True

    # Email
    resend_api_key: str = "re_placeholder"
    from_email: str = "noreply@upwell.app"
    use_mock_email: bool = True

    # Stripe
    stripe_secret_key: str = "sk_test_placeholder"
    stripe_webhook_secret: str = "whsec_placeholder"
    stripe_price_pro: str = "price_pro_placeholder"
    stripe_price_career_plus: str = "price_career_plus_placeholder"
    use_mock_stripe: bool = True

    # Job search
    jsearch_api_key: str = "placeholder"
    serpapi_api_key: str = "placeholder"
    use_mock_jobs: bool = True

    # File storage
    r2_account_id: str = "placeholder"
    r2_access_key_id: str = "placeholder"
    r2_secret_access_key: str = "placeholder"
    r2_bucket_name: str = "upwell-files"
    use_mock_storage: bool = True

    # Monitoring
    sentry_dsn: str = ""

    # App
    frontend_url: str = "http://localhost:3000"
    environment: str = "development"


@lru_cache()
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
