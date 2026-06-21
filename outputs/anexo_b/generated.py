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