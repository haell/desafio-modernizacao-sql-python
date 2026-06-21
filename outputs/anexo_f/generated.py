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