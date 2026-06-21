"""Estado compartilhado entre os nos do grafo LangGraph."""

from typing import Any, Literal, NotRequired, TypedDict


PipelineStatus = Literal["pending", "success", "partial", "failed"]


class PipelineState(TypedDict):
    """Representa os dados que percorrem todas as etapas da pipeline.

    O LangGraph passa este estado de no em no. Cada etapa le os campos que
    precisa e adiciona novas informacoes para as etapas seguintes.
    """

    source_code: str
    schema_context: NotRequired[str | None]
    parsed_result: NotRequired[dict[str, Any]]
    semantic_report: NotRequired[dict[str, Any]]
    generation_report: NotRequired[dict[str, Any]]
    generated_code: NotRequired[str]
    validation_report: NotRequired[dict[str, Any]]
    report: NotRequired[dict[str, Any]]
    status: PipelineStatus
    errors: NotRequired[list[str]]
