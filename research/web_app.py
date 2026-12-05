
from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    jsonify
)

from research.experiment_config import (
    ExperimentConfig,
    EXPERIMENT_DIR
)

from research.agent.session_manager import session_manager

import json
import atexit
import logging

logging.getLogger("werkzeug").setLevel(logging.WARNING)

app = Flask(__name__)



from research.online.dashboard import online
app.register_blueprint(online)

from research.search.dashboard import search
app.register_blueprint(search)

from research.local_dashboard import local_lab
app.register_blueprint(local_lab)



def load_experiments():

    experiments = []

    for path in EXPERIMENT_DIR.glob("*.json"):

        try:

            with open(path, encoding="utf-8") as file:
                experiments.append(json.load(file))

        except (OSError, ValueError):
            continue

    return sorted(
        experiments,
        key=lambda item: item.get("created_at", ""),
        reverse=True
    )


@app.route("/")
def index():

    return render_template(
        "research.html",
        experiments=load_experiments()
    )


@app.route("/create", methods=["POST"])
def create():

    try:

        config = ExperimentConfig(
            project_name=request.form["project_name"].strip(),
            target_url=request.form["target_url"].strip(),
            keyword=request.form["keyword"].strip(),
            country=request.form["country"].strip(),
            device_type=request.form["device_type"],
            browser_mode=request.form["browser_mode"],
            simulation_sessions=int(request.form["sessions"]),
            session_duration=int(request.form["duration"])
        )

        config.save()

        return redirect(url_for("index"))

    except (ValueError, KeyError) as error:

        return render_template(
            "research.html",
            experiments=load_experiments(),
            error=str(error)
        ), 400


@app.route("/agent")
def agent_dashboard():

    return render_template(
        "agent.html",
        experiments=load_experiments()
    )


@app.route("/agent/start", methods=["POST"])
def start_agent():

    experiment_id = request.form.get("experiment_id", "")

    try:

        success, message = session_manager.start(
            experiment_id
        )

        return jsonify({
            "success": success,
            "message": message
        }), 200 if success else 409

    except (ValueError, OSError, KeyError) as error:

        return jsonify({
            "success": False,
            "message": str(error)
        }), 400


@app.route("/agent/stop", methods=["POST"])
def stop_agent():

    success, message = session_manager.stop()

    return jsonify({
        "success": success,
        "message": message
    })


@app.route("/agent/status")
def agent_status():

    return jsonify({
        **session_manager.status(),
        "logs": session_manager.read_logs()
    })


atexit.register(session_manager.stop)


if __name__ == "__main__":

    app.run(
        host="127.0.0.1",
        port=5001,
        debug=False,
        use_reloader=False
    )

