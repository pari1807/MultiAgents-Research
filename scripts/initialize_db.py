import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from database.connection import build_engine, initialize_database


if __name__ == "__main__":
    engine = build_engine()
    initialize_database(engine)
    print("SQLite metadata tables are ready.")

