"""No responsavel pela analise semantica da stored procedure."""

from typing import Any

from modernizer.state import PipelineState


RISK_RULES = {
    "CURSOR": {
        "risk": "cursor_explicit",
        "message": "Cursor explicito identificado.",
        "decision": "Avaliar traducao para consulta em lote ou manter SQL no banco.",
    },
    "FOR UPDATE": {
        "risk": "row_lock",
        "message": "Bloqueio de linha identificado.",
        "decision": "Preservar controle transacional na versao Python.",
    },
    "EXCEPTION": {
        "risk": "exception_block",
        "message": "Bloco de excecao identificado.",
        "decision": "Mapear para tratamento de excecao em Python.",
    },
    "RAISE": {
        "risk": "raise_statement",
        "message": "Comando RAISE identificado.",
        "decision": "Mapear para excecao ou log em Python.",
    },
    "GET DIAGNOSTICS": {
        "risk": "row_count",
        "message": "Uso de GET DIAGNOSTICS identificado.",
        "decision": "Usar rowcount da execucao SQL.",
    },
    "RETURN QUERY": {
        "risk": "set_returning_function",
        "message": "Retorno tabular identificado.",
        "decision": "Retornar lista de registros na funcao Python.",
    },
    "WITH RECURSIVE": {
        "risk": "recursive_cte",
        "message": "CTE recursiva identificada.",
        "decision": "Manter consulta SQL parametrizada para preservar semantica.",
    },
    "jsonb_build_object": {
        "risk": "jsonb_usage",
        "message": "Construcao JSONB identificada.",
        "decision": "Mapear para JSON/dict quando a logica for tratada em Python.",
    },
}


def analyze_semantics_node(state: PipelineState) -> PipelineState:
    """Identifica construcoes relevantes para a traducao SQL para Python."""

    parsed_result = state.get("parsed_result", {})
    errors = list(state.get("errors", []))

    if not parsed_result.get("parse_ok"):
        errors.append("Analise semantica nao executada porque o parsing falhou.")
        return {
            **state,
            "semantic_report": {"analysis_ok": False, "risks": []},
            "status": "failed",
            "errors": errors,
        }

    semantic_report = analyze_parsed_result(parsed_result)

    return {
        **state,
        "semantic_report": semantic_report,
        "status": state.get("status", "pending"),
        "errors": errors,
    }


def analyze_parsed_result(parsed_result: dict[str, Any]) -> dict[str, Any]:
    """Gera um relatorio semantico a partir do resultado do parsing."""

    detected_statements = parsed_result.get("detected_statements", [])
    parameters = parsed_result.get("parameters", [])

    return {
        "analysis_ok": True,
        "object_type": parsed_result.get("object_type"),
        "name": parsed_result.get("name"),
        "input_parameters": filter_parameters_by_direction(parameters, "IN"),
        "output_parameters": filter_parameters_by_direction(parameters, "OUT"),
        "has_declared_variables": bool(parsed_result.get("declared_variables")),
        "has_return_value": parsed_result.get("returns") is not None,
        "risks": detect_translation_risks(detected_statements),
        "recommended_strategy": recommend_strategy(parsed_result, detected_statements),
    }


def filter_parameters_by_direction(
    parameters: list[dict[str, str]],
    direction: str,
) -> list[dict[str, str]]:
    """Filtra parametros por direcao declarada na assinatura SQL."""

    return [parameter for parameter in parameters if parameter.get("direction") == direction]


def detect_translation_risks(detected_statements: list[str]) -> list[dict[str, str]]:
    """Mapeia comandos encontrados para riscos e decisoes de traducao."""

    risks = []
    for statement in detected_statements:
        rule = RISK_RULES.get(statement)
        if rule:
            risks.append(
                {
                    "statement": statement,
                    "risk": rule["risk"],
                    "message": rule["message"],
                    "decision": rule["decision"],
                }
            )

    return risks


def recommend_strategy(
    parsed_result: dict[str, Any],
    detected_statements: list[str],
) -> str:
    """Define a estrategia inicial de geracao para a procedure analisada."""

    if "WITH RECURSIVE" in detected_statements or "RETURN QUERY" in detected_statements:
        return "Manter consulta principal em SQL parametrizado e retornar registros em Python."

    if "CURSOR" in detected_statements:
        return "Evitar traducao linha a linha quando houver alternativa em lote."

    if "FOR UPDATE" in detected_statements or parsed_result.get("object_type") == "procedure":
        return "Gerar funcao Python com execucao SQL parametrizada e controle transacional."

    return "Gerar funcao Python simples com SQL parametrizado."
