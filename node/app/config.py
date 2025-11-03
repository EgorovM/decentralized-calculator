"""Configuration management for Node service."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )

    # Service settings
    host: str = "0.0.0.0"
    port: int = 8002
    
    # Orchestrator connection
    orchestrator_ws_url: str = "ws://orchestrator:8000/ws"
    
    # Node identification
    node_id: str = "node-1"
    
    # Logging
    log_level: str = "INFO"
    
    # Reconnection settings
    reconnect_interval: int = 5  # seconds
    max_reconnect_attempts: int = 10


settings = Settings()

