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