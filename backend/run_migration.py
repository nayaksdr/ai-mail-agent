# run_migration.py
import sys
sys.path.append(".")

from app.database import engine
from sqlalchemy import text

with engine.begin() as conn:   # ✅ engine.begin() auto-commits
    try:
        conn.execute(text(
            "ALTER TABLE incoming_emails ADD message_uid NVARCHAR(500) NULL"
        ))
        print("✅ message_uid column added successfully")
    except Exception as e:
        if "already" in str(e).lower() or "duplicate" in str(e).lower():
            print("⚠️  Column already exists — no action needed")
        else:
            print(f"❌ Error: {e}")