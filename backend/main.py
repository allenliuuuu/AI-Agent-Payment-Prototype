from flask import Flask

from api.routes import bp
from db import init_db

init_db()

app = Flask(__name__)

# Manual CORS — no flask-cors dependency needed
@app.after_request
def add_cors(response):
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type,Authorization"
    response.headers["Access-Control-Allow-Methods"] = "GET,POST,OPTIONS"
    return response

@app.route("/", defaults={"path": ""}, methods=["OPTIONS"])
@app.route("/<path:path>", methods=["OPTIONS"])
def handle_options(path):
    from flask import Response
    return Response(status=200)

app.register_blueprint(bp)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000, debug=True)
