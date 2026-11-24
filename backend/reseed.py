import os
import sys
from pathlib import Path

backend_dir = Path(__file__).resolve().parent
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.utils.helpers import seed_demo_data

# Reseed demo database
demo_db = backend_dir / "data" / "demo_retail_inventory.db"
print(f"Reseeding demo database: {demo_db}")
eng_demo = create_engine(f"sqlite:///{demo_db.resolve()}")
SessionDemo = sessionmaker(bind=eng_demo)
db_demo = SessionDemo()
seed_demo_data(db_demo, force_reset=True)
db_demo.close()
print("Demo database reseeded successfully with 10 shelves.")

# Reseed default database
default_db = backend_dir / "data" / "retail_inventory.db"
if default_db.exists():
    print(f"Reseeding default database: {default_db}")
    eng_def = create_engine(f"sqlite:///{default_db.resolve()}")
    SessionDef = sessionmaker(bind=eng_def)
    db_def = SessionDef()
    seed_demo_data(db_def, force_reset=True)
    db_def.close()
    print("Default database reseeded successfully with 10 shelves.")
