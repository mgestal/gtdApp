"""Borrar notificaciones leídas de la campana: se ocultan con una marca de borrado.
No se eliminan los registros de envío, que evitan que el worker repita los avisos."""


def upgrade(ctx):
    ctx.exec_sql("ALTER TABLE notification_reads ADD COLUMN dismissed_at_utc DATETIME DEFAULT NULL")
    ctx.exec_sql("ALTER TABLE role_alert_deliveries ADD COLUMN dismissed_at_utc DATETIME DEFAULT NULL")
