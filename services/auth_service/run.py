import os
import sys 
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app import create_app
from app.extensions import db


app = create_app()

if __name__ == '__main__':
    host = os.environ["AUTH_HOST"]
    port = int(os.environ["AUTH_PORT"])
    debug = os.environ["FLASK_DEBUG"].lower() == "true"

    with app.app_context():
        db.create_all()
    app.run(host=host, port=port, debug=debug)