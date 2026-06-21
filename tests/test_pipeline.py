"""Testes basicos da pipeline de modernizacao."""

import ast
from pathlib import Path

from fastapi.testclient import TestClient

from modernizer.api import app
from modernizer.graph import graph


def test_health_endpoint_returns_ok() -> None:
    """Verifica o endpoint obrigatorio de saude da API."""

    client = TestClient(app)

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_graph_modernizes_anexo_b_successfully() -> None:
    """Verifica a execucao da pipeline para o caso simples do Anexo B."""

    source_code = Path("examples/procedures/anexo_b_fn_saldo_cliente.sql").read_text()

    final_state = graph.invoke(
        {
            "source_code": source_code,
            "schema_context": None,
            "status": "pending",
            "errors": [],
        }
    )

    assert final_state["status"] == "success"
    assert final_state["parsed_result"]["name"] == "fn_saldo_cliente"
    assert final_state["generation_report"]["template"] == "fn_saldo_cliente"
    assert final_state["validation_report"]["python_ast_valid"] is True


def test_generated_outputs_are_valid_python() -> None:
    """Verifica se todos os codigos gerados em outputs possuem sintaxe Python valida."""

    generated_files = sorted(Path("outputs").glob("*/generated.py"))

    assert generated_files

    for generated_file in generated_files:
        ast.parse(generated_file.read_text(encoding="utf-8"))
