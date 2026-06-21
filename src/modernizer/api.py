"""Camada de API HTTP da pipeline de modernizacao."""

from fastapi import FastAPI

from modernizer.graph import graph
from modernizer.persistence.database import get_connection
from modernizer.persistence.repository import save_modernization_history
from modernizer.schemas import HealthResponse, ModernizeRequest, ModernizeResponse


app = FastAPI(title="Pipeline de Modernizacao SQL para Python")


@app.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    """Retorna o status basico da aplicacao."""

    return HealthResponse(status="ok")


@app.post("/modernize", response_model=ModernizeResponse)
def modernize(request: ModernizeRequest) -> ModernizeResponse:
    """Executa a pipeline de modernizacao para uma stored procedure."""

    initial_state = {
        "source_code": request.source_code,
        "schema_context": request.schema_context,
        "status": "pending",
        "errors": [],
    }

    final_state = graph.invoke(initial_state)
    report = build_report(final_state)

    try:
        with get_connection() as connection:
            history_id = save_modernization_history(
                connection=connection,
                source_code=request.source_code,
                generated_code=final_state.get("generated_code", ""),
                report=report,
                status=final_state["status"],
            )
        report["persistence"] = {"saved": True, "history_id": str(history_id)}
    except Exception as exc:
        final_state["status"] = "failed"
        final_state.setdefault("errors", []).append(f"Erro ao persistir execucao: {exc}")
        report["persistence"] = {"saved": False, "error": str(exc)}

    return ModernizeResponse(
        status=final_state["status"],
        generated_code=final_state.get("generated_code", ""),
        report=report,
        errors=final_state.get("errors", []),
    )


def build_report(final_state: dict) -> dict:
    """Monta o relatorio consolidado das etapas da pipeline."""

    return {
        "parsing": final_state.get("parsed_result", {}),
        "semantic_analysis": final_state.get("semantic_report", {}),
        "generation": final_state.get("generation_report", {}),
        "validation": final_state.get("validation_report", {}),
    }
