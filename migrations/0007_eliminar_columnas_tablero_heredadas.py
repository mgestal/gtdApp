"""Elimina tasks.board_col y tasks.board_order (I0003): heredadas del antiguo tablero de proyecto.

El tablero usa project_board_status y project_board_order; nada lee ni escribe estas columnas.
"""


def upgrade(ctx):
    ctx.exec_sql("ALTER TABLE tasks DROP COLUMN IF EXISTS board_col, DROP COLUMN IF EXISTS board_order")
