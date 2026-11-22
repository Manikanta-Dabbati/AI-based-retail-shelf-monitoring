from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker
from app.config import settings

# SQLite connection args for multi-threaded FastAPI access
connect_args = {"check_same_thread": False} if "sqlite" in settings.DATABASE_URL else {}

engine = create_engine(
    settings.DATABASE_URL,
    connect_args=connect_args,
    echo=False,
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def get_db():
    """
    FastAPI dependency yielding a database session per request,
    ensuring proper cleanup upon completion.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def migrate_schema(bind_engine=None):
    """
    Non-destructive schema migration: safely checks and adds missing columns
    to existing SQLite tables without dropping tables or losing historical data.
    """
    target_engine = bind_engine or engine
    from sqlalchemy import text
    try:
        with target_engine.connect() as conn:
            # 1. Inventory table additions
            res_inv = conn.execute(text("PRAGMA table_info(inventory)")).fetchall()
            if res_inv:
                inv_cols = {row[1] for row in res_inv}
                if "visible_facings" not in inv_cols:
                    conn.execute(text("ALTER TABLE inventory ADD COLUMN visible_facings INTEGER DEFAULT 0"))
                if "facing_capacity" not in inv_cols:
                    conn.execute(text("ALTER TABLE inventory ADD COLUMN facing_capacity INTEGER DEFAULT 6"))
                if "confidence_status" not in inv_cols:
                    conn.execute(text("ALTER TABLE inventory ADD COLUMN confidence_status VARCHAR(50) DEFAULT 'CONFIRMED'"))
                if "consecutive_zero_scans" not in inv_cols:
                    conn.execute(text("ALTER TABLE inventory ADD COLUMN consecutive_zero_scans INTEGER DEFAULT 0"))
                if "last_scan_count" not in inv_cols:
                    conn.execute(text("ALTER TABLE inventory ADD COLUMN last_scan_count INTEGER DEFAULT 0"))
                if "last_verified_stock" not in inv_cols:
                    conn.execute(text("ALTER TABLE inventory ADD COLUMN last_verified_stock INTEGER DEFAULT NULL"))
                if "last_image_hash" not in inv_cols:
                    conn.execute(text("ALTER TABLE inventory ADD COLUMN last_image_hash VARCHAR(64) DEFAULT NULL"))
                if "facing_status" not in inv_cols:
                    conn.execute(text("ALTER TABLE inventory ADD COLUMN facing_status VARCHAR(50) DEFAULT 'NORMAL'"))
                if "verification_needed" not in inv_cols:
                    conn.execute(text("ALTER TABLE inventory ADD COLUMN verification_needed BOOLEAN DEFAULT 0"))

            # 2. StockAlerts table additions
            res_alt = conn.execute(text("PRAGMA table_info(stock_alerts)")).fetchall()
            if res_alt:
                alt_cols = {row[1] for row in res_alt}
                if "confirmation_status" not in alt_cols:
                    conn.execute(text("ALTER TABLE stock_alerts ADD COLUMN confirmation_status VARCHAR(50) DEFAULT 'CONFIRMED'"))
                if "resolved_by" not in alt_cols:
                    conn.execute(text("ALTER TABLE stock_alerts ADD COLUMN resolved_by VARCHAR(100)"))

            # 3. Shelves table additions
            res_shelf = conn.execute(text("PRAGMA table_info(shelves)")).fetchall()
            if res_shelf:
                shelf_cols = {row[1] for row in res_shelf}
                if "visible_facings" not in shelf_cols:
                    conn.execute(text("ALTER TABLE shelves ADD COLUMN visible_facings INTEGER DEFAULT 0"))
                if "confidence_status" not in shelf_cols:
                    conn.execute(text("ALTER TABLE shelves ADD COLUMN confidence_status VARCHAR(50) DEFAULT 'CONFIRMED'"))

            conn.commit()
    except Exception:
        pass


def init_db(bind_engine=None):
    """
    Initializes database tables and creates initial schema.
    """
    target_engine = bind_engine or engine
    # Import all models so they are registered with Base metadata
    import app.models  # noqa: F401
    Base.metadata.create_all(bind=target_engine)
    migrate_schema(target_engine)
