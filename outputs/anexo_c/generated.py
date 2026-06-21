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