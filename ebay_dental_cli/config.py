"""Configuration management for eBay API credentials and settings."""

from pathlib import Path
from typing import Literal, Optional

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables or .env file."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    ebay_env: Literal["sandbox", "production"] = Field(
        default="sandbox",
        description="eBay environment to use",
    )
    ebay_client_id: Optional[str] = Field(default=None, description="eBay App ID")
    ebay_client_secret: Optional[str] = Field(
        default=None, description="eBay Cert ID"
    )
    ebay_ru_name: Optional[str] = Field(
        default=None, description="eBay RuName (redirect URL name)"
    )
    ebay_user_refresh_token: Optional[str] = Field(
        default=None, description="User refresh token for user flows"
    )

    llm_provider: Optional[Literal["xai", "openai", "anthropic"]] = Field(
        default=None, description="LLM provider to use for generation"
    )
    xai_api_key: Optional[str] = Field(default=None, description="xAI API key")
    openai_api_key: Optional[str] = Field(default=None, description="OpenAI API key")
    anthropic_api_key: Optional[str] = Field(
        default=None, description="Anthropic API key"
    )

    @property
    def is_sandbox(self) -> bool:
        """Check if running in sandbox mode."""
        return self.ebay_env == "sandbox"

    @property
    def oauth_base_url(self) -> str:
        """Get OAuth base URL for current environment."""
        if self.is_sandbox:
            return "https://auth.sandbox.ebay.com"
        return "https://auth.ebay.com"

    @property
    def api_base_url(self) -> str:
        """Get API base URL for current environment."""
        if self.is_sandbox:
            return "https://api.sandbox.ebay.com"
        return "https://api.ebay.com"

    @property
    def tokens_file(self) -> Path:
        """Path to tokens storage file."""
        return Path.cwd() / "ebay_tokens.json"


def get_settings() -> Settings:
    """Get application settings singleton."""
    return Settings()
