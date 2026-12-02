import subprocess
import os
import json

from flask import (
    Flask,
    jsonify,
    render_template,
    request
)

from dashboard_mobile import (
    build_main_menu,
    process_email
)

from flask import send_from_directory

app = Flask(__name__)

WEB_USER = "privisight-web-user"

@app.post("/start_detector")
def start_detector():

    try:

        result = subprocess.run(
            [
                "pgrep",
                "-f",
                "detector.py"
            ],
            capture_output=True,
            text=True
        )

        if result.stdout.strip():

            return jsonify(
                {
                    "response":
                        "Detector already running."
                }
            )

        subprocess.Popen(
            [
                "python",
                "detector.py"
            ]
        )

        return jsonify(
            {
                "response":
                    "Detector started."
            }
        )

    except Exception as exc:

        return jsonify(
            {
                "response":
                    f"Failed: {exc}"
            }
        )

@app.route("/")
def index():

    return render_template(
        "dashboard_chat.html",
        initial_message=build_main_menu()
    )

@app.route(
    "/events/<path:filename>"
)
def event_image(filename):

    return send_from_directory(
        "events",
        filename
    )

@app.route("/notifications")
def notifications():

    alerts = []

    if os.path.exists(
        "web_alerts.txt"
    ):

        with open(
            "web_alerts.txt",
            "r"
        ) as f:

            for line in f:

                try:

                    alerts.append(
                        json.loads(
                            line
                        )
                    )

                except:

                    pass

    return jsonify(alerts)

@app.post("/command")
def command():

    data = request.get_json(
        silent=True
    ) or {}

    user_command = (
        data.get(
            "command",
            ""
        )
        .strip()
    )

    if not user_command:

        return jsonify(
            {
                "error":
                    "Please enter a command."
            }
        ), 400

    response = process_email(
        WEB_USER,
        user_command
    )

    if isinstance(
        response,
        dict
    ):

        return jsonify(
            response
        )

    return jsonify(
        {
            "message": response
        }
    )


if __name__ == "__main__":

    app.run(
        host="0.0.0.0",
        port=5000,
        debug=False
    )