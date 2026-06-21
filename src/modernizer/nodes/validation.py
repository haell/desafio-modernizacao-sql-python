"""No responsavel pela validacao do codigo Python gerado."""

import ast

from modernizer.state import PipelineState


def validate_code_node(state: PipelineState) -> PipelineState:
    """Valida o codigo Python gerado pela pipeline."""

    generated_code = state.get("generated_code", "")
    errors = list(state.get("errors", []))
    validation_report = validate_generated_code(generated_code)

    if not validation_report["validation_ok"]:
        errors.extend(validation_report["errors"])

    status = define_status_after_validation(
        current_status=state.get("status", "pending"),
        validation_ok=validation_report["validation_ok"],
        has_generated_code=bool(generated_code),
    )

    return {
        **state,
        "validation_report": validation_report,
        "status": status,
        "errors": errors,
    }


def validate_generated_code(generated_code: str) -> dict[str, object]:
    """Executa validacoes estaticas minimas sobre o codigo gerado."""

    if not generated_code.strip():
        return {
            "validation_ok": False,
            "python_ast_valid": False,
            "errors": ["Codigo gerado vazio."],
        }

    try:
        ast.parse(generated_code)
    except SyntaxError as exc:
        return {
            "validation_ok": False,
            "python_ast_valid": False,
            "errors": [f"Erro de sintaxe Python: {exc.msg}."],
        }

    return {
        "validation_ok": True,
        "python_ast_valid": True,
        "errors": [],
    }


def define_status_after_validation(
    current_status: str,
    validation_ok: bool,
    has_generated_code: bool,
) -> str:
    """Define o status final da execucao apos a validacao."""

    if current_status == "failed":
        return "failed"

    if validation_ok:
        return "success"

    if has_generated_code:
        return "partial"

    return "failed"
