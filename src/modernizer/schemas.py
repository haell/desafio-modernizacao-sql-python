"""Modelos de entrada e saida da API."""

from typing import Any, Literal

from pydantic import BaseModel, Field


class ModernizeRequest(BaseModel):
    """Dados recebidos pelo endpoint de modernizacao."""

    source_code: str = Field(min_length=1)
    schema_context: str | None = None


class ModernizeResponse(BaseModel):
    """Resposta devolvida apos a execucao da pipeline."""

    status: Literal["pending", "success", "partial", "failed"]
    generated_code: str
    report: dict[str, Any]
    errors: list[str]


class HealthResponse(BaseModel):
    """Resposta do endpoint de saude da aplicacao."""

    status: str
