"""No responsavel pelo parsing da stored procedure PL/pgSQL."""

import re
from typing import Any

from modernizer.state import PipelineState


OBJECT_PATTERN = re.compile(
    r"CREATE\s+OR\s+REPLACE\s+(FUNCTION|PROCEDURE)\s+([a-zA-Z_][\w]*)\s*\(",
    re.IGNORECASE,
)

RETURNS_PATTERN = re.compile(
    r"\bRETURNS\s+(.*?)\s+LANGUAGE\b",
    re.IGNORECASE | re.DOTALL,
)

DECLARE_PATTERN = re.compile(
    r"\bDECLARE\b(.*?)\bBEGIN\b",
    re.IGNORECASE | re.DOTALL,
)

PARAMETERS_PATTERN = re.compile(
    r"CREATE\s+OR\s+REPLACE\s+(?:FUNCTION|PROCEDURE)\s+[a-zA-Z_][\w]*\s*\((.*?)\)\s*(?:RETURNS|LANGUAGE)",
    re.IGNORECASE | re.DOTALL,
)


def parse_procedure_node(state: PipelineState) -> PipelineState:
    """Extrai informacoes estruturais basicas da procedure recebida.

    Esta etapa nao tenta entender toda a linguagem PL/pgSQL. O objetivo e
    produzir uma representacao suficiente para orientar as proximas etapas da
    pipeline e compor o relatorio de execucao.
    """

    source_code = state["source_code"]
    errors = list(state.get("errors", []))

    try:
        parsed_result = parse_source_code(source_code)
        status = state.get("status", "pending")
    except ValueError as exc:
        parsed_result = {"parse_ok": False}
        errors.append(str(exc))
        status = "failed"

    return {
        **state,
        "parsed_result": parsed_result,
        "status": status,
        "errors": errors,
    }


def parse_source_code(source_code: str) -> dict[str, Any]:
    """Converte o texto PL/pgSQL em uma estrutura simples de dicionario."""

    object_match = OBJECT_PATTERN.search(source_code)
    if not object_match:
        raise ValueError("Nao foi possivel identificar FUNCTION ou PROCEDURE.")

    object_type = object_match.group(1).lower()
    object_name = object_match.group(2)

    return {
        "parse_ok": True,
        "object_type": object_type,
        "name": object_name,
        "parameters": extract_parameters(source_code),
        "returns": extract_returns(source_code),
        "declared_variables": extract_declared_variables(source_code),
        "detected_statements": detect_statements(source_code),
    }


def extract_parameters(source_code: str) -> list[dict[str, str]]:
    """Extrai parametros declarados na assinatura da function ou procedure."""

    parameters_match = PARAMETERS_PATTERN.search(source_code)
    if not parameters_match:
        return []

    raw_parameters = parameters_match.group(1).strip()
    if not raw_parameters:
        return []

    parameters = []
    for raw_parameter in split_sql_list(raw_parameters):
        tokens = raw_parameter.split()
        if not tokens:
            continue

        direction = "IN"
        if tokens[0].upper() in {"IN", "OUT", "INOUT"}:
            direction = tokens[0].upper()
            tokens = tokens[1:]

        if len(tokens) < 2:
            continue

        parameters.append(
            {
                "name": tokens[0],
                "type": " ".join(tokens[1:]),
                "direction": direction,
            }
        )

    return parameters


def extract_returns(source_code: str) -> str | None:
    """Extrai a declaracao RETURNS quando o objeto SQL for uma function."""

    returns_match = RETURNS_PATTERN.search(source_code)
    if not returns_match:
        return None

    return normalize_whitespace(returns_match.group(1))


def extract_declared_variables(source_code: str) -> list[dict[str, str]]:
    """Extrai variaveis declaradas no bloco DECLARE."""

    declare_match = DECLARE_PATTERN.search(source_code)
    if not declare_match:
        return []

    variables = []
    for raw_declaration in split_declarations(declare_match.group(1)):
        line = raw_declaration.strip().rstrip(";")
        if not line:
            continue

        tokens = line.split()
        if len(tokens) < 2:
            continue

        variables.append(
            {
                "name": tokens[0],
                "type": " ".join(tokens[1:]),
            }
        )

    return variables


def split_declarations(declare_block: str) -> list[str]:
    """Separa declaracoes PL/pgSQL completas terminadas por ponto e virgula."""

    declarations = []
    current = []
    quote_char = None

    for char in declare_block:
        current.append(char)

        if char in {"'", '"'}:
            quote_char = None if quote_char == char else char

        if char == ";" and quote_char is None:
            declarations.append("".join(current).strip())
            current = []

    if current and "".join(current).strip():
        declarations.append("".join(current).strip())

    return declarations


def detect_statements(source_code: str) -> list[str]:
    """Lista comandos e construcoes relevantes encontrados no SQL."""

    statement_keywords = [
        "SELECT",
        "INSERT",
        "UPDATE",
        "DELETE",
        "RETURN",
        "RETURN QUERY",
        "RAISE",
        "EXCEPTION",
        "GET DIAGNOSTICS",
        "CURSOR",
        "LOOP",
        "CASE",
        "WITH RECURSIVE",
        "FOR UPDATE",
        "jsonb_build_object",
    ]

    detected = []
    upper_source = source_code.upper()
    for keyword in statement_keywords:
        if keyword.upper() in upper_source:
            detected.append(keyword)

    return detected


def split_sql_list(value: str) -> list[str]:
    """Separa uma lista SQL por virgulas fora de parenteses."""

    items = []
    current = []
    depth = 0

    for char in value:
        if char == "(":
            depth += 1
        elif char == ")":
            depth -= 1

        if char == "," and depth == 0:
            items.append("".join(current).strip())
            current = []
            continue

        current.append(char)

    if current:
        items.append("".join(current).strip())

    return items


def normalize_whitespace(value: str) -> str:
    """Remove quebras e espacos repetidos de um trecho SQL."""

    return re.sub(r"\s+", " ", value).strip()
