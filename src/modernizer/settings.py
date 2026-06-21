"""Configuracoes carregadas a partir de variaveis de ambiente."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configuracoes da aplicacao carregadas do ambiente."""

    database_url: str = "postgresql://modernizer:modernizer@localhost:5432/modernizer"
    app_env: str = "local"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")


settings = Settings()
