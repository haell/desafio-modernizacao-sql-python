"""No responsavel pela geracao do codigo Python."""

from textwrap import dedent
from typing import Any

from modernizer.state import PipelineState


def generate_code_node(state: PipelineState) -> PipelineState:
    """Gera codigo Python a partir dos resultados de parsing e analise."""

    parsed_result = state.get("parsed_result", {})
    semantic_report = state.get("semantic_report", {})
    errors = list(state.get("errors", []))

    if not semantic_report.get("analysis_ok"):
        errors.append("Geracao nao executada porque a analise semantica falhou.")
        return {
            **state,
            "generated_code": "",
            "generation_report": {"generation_ok": False},
            "status": "failed",
            "errors": errors,
        }

    generated_code, generation_report = generate_python_code(parsed_result, semantic_report)
    status = state.get("status", "pending")

    if not generated_code:
        errors.append("Nao existe template de geracao para a procedure informada.")
        status = "partial"

    return {
        **state,
        "generated_code": generated_code,
        "generation_report": generation_report,
        "status": status,
        "errors": errors,
    }


def generate_python_code(
    parsed_result: dict[str, Any],
    semantic_report: dict[str, Any],
) -> tuple[str, dict[str, Any]]:
    """Seleciona a estrategia de geracao conforme o objeto SQL identificado."""

    object_name = parsed_result.get("name")

    if object_name == "fn_saldo_cliente":
        return generate_fn_saldo_cliente(), {
            "generation_ok": True,
            "strategy": semantic_report.get("recommended_strategy"),
            "template": "fn_saldo_cliente",
        }

    if object_name == "sp_atualizar_status_contas_inativas":
        return generate_sp_atualizar_status_contas_inativas(), {
            "generation_ok": True,
            "strategy": semantic_report.get("recommended_strategy"),
            "template": "sp_atualizar_status_contas_inativas",
        }

    return "", {
        "generation_ok": False,
        "strategy": semantic_report.get("recommended_strategy"),
        "template": None,
    }


def generate_fn_saldo_cliente() -> str:
    """Gera a versao Python da function fn_saldo_cliente."""

    return dedent(
        '''
        """Codigo gerado para fn_saldo_cliente."""

        from decimal import Decimal
        from typing import Any


        def fn_saldo_cliente(conn: Any, p_cliente_id: int) -> Decimal:
            """Retorna o saldo total das contas ativas de um cliente."""

            query = """
                SELECT COALESCE(SUM(saldo), 0)
                  FROM contas
                 WHERE cliente_id = %s
                   AND status = 'ATIVA'
            """

            # A consulta original permanece no banco para preservar a semantica SQL.
            with conn.cursor() as cursor:
                cursor.execute(query, (p_cliente_id,))
                row = cursor.fetchone()

            # COALESCE garante retorno numerico no SQL, mas a checagem protege a saida.
            if row is None:
                return Decimal("0")

            return row[0]
        '''
    ).strip()


def generate_sp_atualizar_status_contas_inativas() -> str:
    """Gera a versao Python da procedure sp_atualizar_status_contas_inativas."""

    return dedent(
        '''
        """Codigo gerado para sp_atualizar_status_contas_inativas."""

        from typing import Any


        def sp_atualizar_status_contas_inativas(conn: Any, p_dias: int) -> dict[str, int]:
            """Marca contas inativas e retorna a quantidade de linhas afetadas."""

            if p_dias is None or p_dias <= 0:
                raise ValueError(f"Parametro p_dias deve ser positivo, recebido: {p_dias}")

            update_query = """
                UPDATE contas c
                   SET status = 'INATIVA'
                 WHERE c.status = 'ATIVA'
                   AND NOT EXISTS (
                        SELECT 1
                          FROM transacoes t
                         WHERE (t.conta_origem_id = c.id OR t.conta_destino_id = c.id)
                           AND t.data_transacao >= NOW() - (%s || ' days')::INTERVAL
                   )
            """

            insert_log_query = """
                INSERT INTO log_auditoria (entidade, acao, detalhes)
                VALUES (
                    'contas',
                    'INATIVACAO_LOTE',
                    jsonb_build_object('dias', %s, 'afetadas', %s)
                )
            """

            # A operacao altera dados, por isso deve ser executada dentro de transacao.
            with conn.cursor() as cursor:
                cursor.execute(update_query, (p_dias,))
                p_afetadas = cursor.rowcount
                cursor.execute(insert_log_query, (p_dias, p_afetadas))

            return {"p_afetadas": p_afetadas}
        '''
    ).strip()
