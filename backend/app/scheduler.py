from apscheduler.schedulers.background import BackgroundScheduler
from sqlalchemy import text
from app.database import SessionLocal
from datetime import datetime

def update_server_status():
    db = SessionLocal()
    try:
        # 1️⃣ Update next_slot
        next_slot_sql = text("""
            UPDATE servers s
            SET next_slot = sub.min_start
            FROM (
                SELECT server_id, MIN(start_time) AS min_start
                FROM bookings
                WHERE start_time > now()
                GROUP BY server_id
            ) sub
            WHERE s.id = sub.server_id;
        """)

        db.execute(next_slot_sql)

        # 2️⃣ Update status
        status_sql = text("""
            WITH active AS (
                SELECT DISTINCT server_id
                FROM bookings
                WHERE now() >= start_time AND now() < end_time
            )
            UPDATE servers s
            SET status = CASE
                WHEN s.id IN (SELECT server_id FROM active) THEN 'in_use'::server_status
                WHEN s.next_slot IS NULL THEN 'available'::server_status
                WHEN s.next_slot <= now() THEN 'available'::server_status
                ELSE 'reserved'::server_status
            END;
        """)

        db.execute(status_sql)

        db.commit()
        print("[CRON] Server statuses updated at", datetime.now())

    except Exception as e:
        print("[CRON ERROR]", e)

    finally:
        db.close()


def start_scheduler():
    scheduler = BackgroundScheduler()
    scheduler.add_job(update_server_status, "interval", seconds=120)
    scheduler.start()
