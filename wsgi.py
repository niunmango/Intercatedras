import os
from app import create_app

env = os.environ.get("FLASK_ENV", "production" if os.environ.get("PRODUCTION") == "1" else "development")
app = create_app(env)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("WEB_PORT", 5000)), debug=True)
