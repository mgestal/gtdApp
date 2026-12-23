#!/usr/bin/env python3
"""Send due Telegram reminders once; intended to run every 15 minutes from cron."""

import argparse
import sys
import time
from zoneinfo import ZoneInfo

from flask import g

from gtd import holidays
from gtd.config import load_config
from gtd.core import app
from gtd.db import db
from gtd.role_alerts import run_role_alerts
from gtd.schema import ensure_schema_updates
from gtd.utils import _today_madrid
from reminders import load_reminder_token, notification_hours, run_worker
from telegram_gtdAppbot import load_chat_id


def main() -> int:
    with app.app_context():
        try:
            ensure_schema_updates()
            # Festivos del año actual y el siguiente en caché (solo descarga lo que falta).
            year = _today_madrid().year
            try:
                holiday_errors = holidays.ensure_cached([year, year + 1])
            except OSError as exc:
                holiday_errors = [str(exc)]
            if holiday_errors:
                print(f"Festivos no actualizados: {holiday_errors}", file=sys.stderr)
            cfg = load_config().get("app", {})
            start, end = notification_hours(cfg)
            tz = ZoneInfo(cfg.get("timezone", "Europe/Madrid"))
            counts = run_worker(
                db(), tz,
                load_reminder_token, load_chat_id, cfg.get("public_url", ""), start, end,
            )
            print(f"Recordatorios: {counts}")
            role_counts = run_role_alerts(
                tz, start, end, load_reminder_token, load_chat_id, cfg.get("public_url", ""),
            )
            print(f"Avisos por etiqueta: {role_counts}")
            return 1 if counts["failed"] or role_counts["failed"] else 0
        except Exception as exc:
            print(f"No se pudo ejecutar el envío de recordatorios ({type(exc).__name__}): {exc}",
                  file=sys.stderr)
            return 1
        finally:
            conn = getattr(g, "db_conn", None)
            if conn:
                conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--loop", action="store_true", help="Ejecutar cada 15 minutos, para Docker")
    args = parser.parse_args()
    if args.loop:
        while True:
            main()
            time.sleep(15 * 60)
    else:
        raise SystemExit(main())
