import uvicorn
import sys
import os
from pathlib import Path

# Add backend directory to sys.path so 'app' module can be imported anywhere
backend_dir = Path(__file__).resolve().parent
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

if __name__ == "__main__":
    # Support --demo CLI flag to automatically bind to the synthetic demonstration database
    if "--demo" in sys.argv:
        demo_db = backend_dir / "data" / "demo_retail_inventory.db"
        os.environ["DATABASE_URL"] = f"sqlite:///{demo_db.resolve()}"
        print(f"  [DEMO MODE] Bound to synthetic demo database: {demo_db}")

    print("=" * 70)
    print("  AI-Based Retail Shelf Monitoring & Inventory Intelligence System")
    print("  Starting FastAPI server on http://127.0.0.1:8000")
    print("  Interactive Swagger Docs: http://127.0.0.1:8000/docs")
    print("=" * 70)
    uvicorn.run(
        "app.main:app",
        host="127.0.0.1",
        port=8000,
        reload=True,
        log_level="info",
        app_dir=str(backend_dir),
    )
