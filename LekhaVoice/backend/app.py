import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from flask import Flask, send_from_directory
import database, routes

FRONT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "frontend")
app = Flask(__name__, static_folder=FRONT, static_url_path="")
app.secret_key = os.environ.get("SECRET_KEY", "lekhavoice-dev-secret-change-me")
app.config.update(SESSION_COOKIE_SAMESITE="Lax", PERMANENT_SESSION_LIFETIME=60 * 60 * 24 * 30)
app.register_blueprint(routes.bp)
database.init_db()


@app.get("/")
def index():
    return send_from_directory(FRONT, "index.html")


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
