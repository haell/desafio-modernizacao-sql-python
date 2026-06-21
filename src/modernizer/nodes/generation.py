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

    if object_name == "sp_transferir_entre_contas":
        return generate_sp_transferir_entre_contas(), {
            "generation_ok": True,
            "strategy": semantic_report.get("recommended_strategy"),
            "template": "sp_transferir_entre_contas",
        }

    if object_name == "sp_processar_lote_taxas":
        return generate_sp_processar_lote_taxas(), {
            "generation_ok": True,
            "strategy": semantic_report.get("recommended_strategy"),
            "template": "sp_processar_lote_taxas",
        }

    if object_name == "sp_relatorio_mensal_cliente":
        return generate_sp_relatorio_mensal_cliente(), {
            "generation_ok": True,
            "strategy": semantic_report.get("recommended_strategy"),
            "template": "sp_relatorio_mensal_cliente",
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


def generate_sp_transferir_entre_contas() -> str:
    """Gera a versao Python da procedure sp_transferir_entre_contas."""

    return dedent(
        '''
        """Codigo gerado para sp_transferir_entre_contas."""

        from decimal import Decimal
        from typing import Any


        def sp_transferir_entre_contas(
            conn: Any,
            p_conta_origem: int,
            p_conta_destino: int,
            p_valor: Decimal,
        ) -> None:
            """Transfere valor entre contas preservando validacoes e auditoria."""

            if p_valor is None or p_valor <= 0:
                raise ValueError(f"Valor invalido para transferencia: {p_valor}")

            if p_conta_origem == p_conta_destino:
                raise ValueError("Conta de origem e destino nao podem ser iguais")

            try:
                with conn.cursor() as cursor:
                    # FOR UPDATE preserva o bloqueio de linha usado pela procedure original.
                    cursor.execute(
                        "SELECT saldo, status FROM contas WHERE id = %s FOR UPDATE",
                        (p_conta_origem,),
                    )
                    origem = cursor.fetchone()

                    cursor.execute(
                        "SELECT status FROM contas WHERE id = %s FOR UPDATE",
                        (p_conta_destino,),
                    )
                    destino = cursor.fetchone()

                    if origem is None:
                        raise ValueError(f"Conta de origem {p_conta_origem} nao encontrada")

                    if destino is None:
                        raise ValueError(f"Conta de destino {p_conta_destino} nao encontrada")

                    v_saldo_origem, v_status_origem = origem
                    (v_status_destino,) = destino

                    if v_status_origem != "ATIVA" or v_status_destino != "ATIVA":
                        raise ValueError("Ambas as contas precisam estar ATIVAS")

                    if v_saldo_origem < p_valor:
                        raise ValueError(
                            f"Saldo insuficiente: saldo={v_saldo_origem} valor={p_valor}"
                        )

                    cursor.execute(
                        "UPDATE contas SET saldo = saldo - %s WHERE id = %s",
                        (p_valor, p_conta_origem),
                    )
                    cursor.execute(
                        "UPDATE contas SET saldo = saldo + %s WHERE id = %s",
                        (p_valor, p_conta_destino),
                    )
                    cursor.execute(
                        """
                        INSERT INTO transacoes (
                            conta_origem_id,
                            conta_destino_id,
                            tipo,
                            valor
                        )
                        VALUES (%s, %s, 'TRANSFERENCIA', %s)
                        """,
                        (p_conta_origem, p_conta_destino, p_valor),
                    )
                    cursor.execute(
                        """
                        INSERT INTO log_auditoria (entidade, entidade_id, acao, detalhes)
                        VALUES (
                            'transacoes',
                            NULL,
                            'TRANSFERENCIA_OK',
                            jsonb_build_object(
                                'origem', %s,
                                'destino', %s,
                                'valor', %s
                            )
                        )
                        """,
                        (p_conta_origem, p_conta_destino, p_valor),
                    )
            except Exception as exc:
                with conn.cursor() as cursor:
                    cursor.execute(
                        """
                        INSERT INTO log_auditoria (entidade, acao, detalhes)
                        VALUES (
                            'transacoes',
                            'TRANSFERENCIA_ERRO',
                            jsonb_build_object(
                                'origem', %s,
                                'destino', %s,
                                'valor', %s,
                                'erro', %s
                            )
                        )
                        """,
                        (p_conta_origem, p_conta_destino, p_valor, str(exc)),
                    )
                raise
        '''
    ).strip()


def generate_sp_processar_lote_taxas() -> str:
    """Gera a versao Python da procedure sp_processar_lote_taxas."""

    return dedent(
        '''
        """Codigo gerado para sp_processar_lote_taxas."""

        from datetime import date
        from decimal import Decimal
        from typing import Any


        def sp_processar_lote_taxas(conn: Any, p_data_referencia: date) -> None:
            """Processa tarifas das transacoes efetivadas em uma data."""

            query_transacoes = """
                SELECT id, conta_origem_id, tipo, valor
                  FROM transacoes
                 WHERE DATE(data_transacao) = %s
                   AND status = 'EFETIVADA'
                   AND tipo <> 'TARIFA'
            """

            query_taxa = """
                SELECT percentual, valor_minimo
                  FROM taxas
                 WHERE tipo_operacao = %s
                   AND vigente_de <= %s
                   AND (vigente_ate IS NULL OR vigente_ate >= %s)
                 ORDER BY vigente_de DESC
                 LIMIT 1
            """

            v_total_taxas = Decimal("0")
            v_count = 0

            with conn.cursor() as cursor:
                # O cursor PL/pgSQL foi traduzido para leitura das linhas e loop em Python.
                cursor.execute(query_transacoes, (p_data_referencia,))
                transacoes = cursor.fetchall()

                for v_id, v_origem, v_tipo, v_valor in transacoes:
                    cursor.execute(query_taxa, (v_tipo, p_data_referencia, p_data_referencia))
                    taxa_row = cursor.fetchone()

                    if taxa_row is None:
                        continue

                    v_percentual, v_minimo = taxa_row
                    v_taxa = max(v_valor * v_percentual / Decimal("100.0"), v_minimo)

                    if v_tipo == "SAQUE":
                        v_taxa = v_taxa * Decimal("1.10")
                    elif v_tipo != "TRANSFERENCIA":
                        v_taxa = v_taxa * Decimal("0.90")

                    if v_origem is None:
                        continue

                    cursor.execute(
                        "UPDATE contas SET saldo = saldo - %s WHERE id = %s",
                        (v_taxa, v_origem),
                    )
                    cursor.execute(
                        """
                        INSERT INTO transacoes (conta_origem_id, tipo, valor, status)
                        VALUES (%s, 'TARIFA', %s, 'EFETIVADA')
                        """,
                        (v_origem, v_taxa),
                    )
                    cursor.execute(
                        """
                        INSERT INTO log_auditoria (entidade, entidade_id, acao, detalhes)
                        VALUES (
                            'transacoes',
                            %s,
                            'TARIFA_APLICADA',
                            jsonb_build_object(
                                'transacao_origem', %s,
                                'tipo_origem', %s,
                                'valor_origem', %s,
                                'percentual', %s,
                                'taxa_aplicada', %s
                            )
                        )
                        """,
                        (v_id, v_id, v_tipo, v_valor, v_percentual, v_taxa),
                    )

                    v_total_taxas = v_total_taxas + v_taxa
                    v_count = v_count + 1

                cursor.execute(
                    """
                    INSERT INTO log_auditoria (entidade, acao, detalhes)
                    VALUES (
                        'lote_taxas',
                        'LOTE_PROCESSADO',
                        jsonb_build_object(
                            'data_referencia', %s,
                            'transacoes', %s,
                            'total_taxas', %s
                        )
                    )
                    """,
                    (p_data_referencia, v_count, v_total_taxas),
                )
        '''
    ).strip()


def generate_sp_relatorio_mensal_cliente() -> str:
    """Gera a versao Python da function sp_relatorio_mensal_cliente."""

    return dedent(
        '''
        """Codigo gerado para sp_relatorio_mensal_cliente."""

        from datetime import date
        from decimal import Decimal
        from typing import Any


        def sp_relatorio_mensal_cliente(
            conn: Any,
            p_cliente_id: int,
            p_data_inicio: date,
            p_data_fim: date,
        ) -> list[dict[str, Any]]:
            """Gera relatorio mensal de movimentacao de um cliente."""

            if p_data_inicio > p_data_fim:
                raise ValueError(
                    f"Periodo invalido: inicio {p_data_inicio} > fim {p_data_fim}"
                )

            v_saldo_atual = Decimal("0")

            try:
                with conn.cursor() as cursor:
                    # A chamada aninhada foi mantida no banco para preservar a regra original.
                    cursor.execute("SELECT fn_saldo_cliente(%s)", (p_cliente_id,))
                    saldo_row = cursor.fetchone()
                    if saldo_row is not None and saldo_row[0] is not None:
                        v_saldo_atual = saldo_row[0]

                    query = """
                        WITH RECURSIVE meses AS (
                            SELECT DATE_TRUNC('month', %s::DATE)::DATE AS mes
                            UNION ALL
                            SELECT (mes + INTERVAL '1 month')::DATE
                              FROM meses
                             WHERE mes < DATE_TRUNC('month', %s::DATE)
                        ),
                        movimento AS (
                            SELECT
                                DATE_TRUNC('month', t.data_transacao)::DATE AS mes,
                                SUM(CASE WHEN t.conta_destino_id IN (
                                        SELECT id FROM contas WHERE cliente_id = %s
                                    ) THEN t.valor ELSE 0 END) AS creditos,
                                SUM(CASE WHEN t.conta_origem_id IN (
                                        SELECT id FROM contas WHERE cliente_id = %s
                                    ) THEN t.valor ELSE 0 END) AS debitos,
                                COUNT(*) AS qtd
                              FROM transacoes t
                             WHERE t.status = 'EFETIVADA'
                               AND t.data_transacao >= %s
                               AND t.data_transacao < %s::DATE + INTERVAL '1 day'
                               AND (
                                   t.conta_origem_id IN (
                                       SELECT id FROM contas WHERE cliente_id = %s
                                   )
                                OR t.conta_destino_id IN (
                                       SELECT id FROM contas WHERE cliente_id = %s
                                   )
                               )
                             GROUP BY 1
                        )
                        SELECT
                            m.mes AS mes_referencia,
                            COALESCE(mv.creditos, 0) AS total_creditos,
                            COALESCE(mv.debitos, 0) AS total_debitos,
                            %s + COALESCE(mv.creditos, 0) - COALESCE(mv.debitos, 0)
                                AS saldo_consolidado,
                            COALESCE(mv.qtd, 0)::INT AS qtd_transacoes
                          FROM meses m
                          LEFT JOIN movimento mv ON mv.mes = m.mes
                         ORDER BY m.mes
                    """

                    cursor.execute(
                        query,
                        (
                            p_data_inicio,
                            p_data_fim,
                            p_cliente_id,
                            p_cliente_id,
                            p_data_inicio,
                            p_data_fim,
                            p_cliente_id,
                            p_cliente_id,
                            v_saldo_atual,
                        ),
                    )
                    rows = cursor.fetchall()

                return [
                    {
                        "mes_referencia": row[0],
                        "total_creditos": row[1],
                        "total_debitos": row[2],
                        "saldo_consolidado": row[3],
                        "qtd_transacoes": row[4],
                    }
                    for row in rows
                ]
            except Exception:
                return [
                    {
                        "mes_referencia": p_data_inicio.replace(day=1),
                        "total_creditos": Decimal("0"),
                        "total_debitos": Decimal("0"),
                        "saldo_consolidado": v_saldo_atual,
                        "qtd_transacoes": 0,
                    }
                ]
        '''
    ).strip()
