import os
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, declarative_base   # ✅ ADD THIS
from sqlalchemy.orm import sessionmaker
from dotenv import load_dotenv
from pathlib import Path

# ✅ Consistent with all other files in the project
load_dotenv(dotenv_path=Path(__file__).resolve().parent.parent / ".env")

SERVER   = os.getenv("DB_SERVER", "localhost\\SQLEXPRESS02")
DATABASE = os.getenv("DB_NAME",   "AiMailAgentDBLive")

connection_string = (
    f"mssql+pyodbc://@{SERVER}/{DATABASE}"
    "?driver=ODBC+Driver+17+for+SQL+Server"
    "&trusted_connection=yes"
)

engine = create_engine(connection_string, echo=False)

# ✅ THIS LINE IS REQUIRED
Base = declarative_base()

# Test database connection
try:
    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))
    print(f"[Database] Connected to {SERVER}/{DATABASE}")
except Exception as e:
    raise RuntimeError(
        f"[Database] Could not connect to SQL Server — "
        f"check DB_SERVER and DB_NAME in .env\nDetails: {e}"
    )

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()