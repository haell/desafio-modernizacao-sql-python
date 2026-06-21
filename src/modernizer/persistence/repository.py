"""Operacoes de persistencia da tabela modernization_history."""

import json
from typing import Any
from uuid import UUID, uuid4

from modernizer.state import PipelineStatus


def save_modernization_history(
    connection: Any,
    source_code: str,
    generated_code: str,
    report: dict[str, Any],
    status: PipelineStatus,
) -> UUID:
    """Salva uma execucao da pipeline na tabela modernization_history."""

    history_id = uuid4()

    with connection.cursor() as cursor:
        cursor.execute(
            """
            INSERT INTO modernization_history (
                id,
                source_code,
                generated_code,
                report,
                status
            )
            VALUES (%s, %s, %s, %s::jsonb, %s)
            """,
            (
                history_id,
                source_code,
                generated_code,
                json.dumps(report),
                status,
            ),
        )

    return history_id
