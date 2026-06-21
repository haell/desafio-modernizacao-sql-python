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