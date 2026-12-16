from flask import Flask, jsonify
from flask_cors import CORS
from sqlalchemy import text
from config import Config
from database import db
from routes.teachers import teachers_bp
from routes.subjects import subjects_bp
from routes.timetable import timetable_bp
from routes.leaves import leaves_bp
from routes.policy import policy_bp



def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    CORS(app)


    db.init_app(app)
    app.register_blueprint(teachers_bp)
    app.register_blueprint(subjects_bp)
    app.register_blueprint(timetable_bp)
    app.register_blueprint(leaves_bp)
    app.register_blueprint(policy_bp)


    @app.route("/health", methods=["GET"])
    def health_check():
        try:
            with db.engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            return jsonify({"status": "ok", "database": "connected"}), 200
        except Exception as exc:
            return jsonify({"status": "error", "database": str(exc)}), 500

    @app.errorhandler(404)
    def not_found(_err):
        return jsonify({"error": "Resource not found"}), 404

    @app.errorhandler(500)
    def internal_error(_err):
        db.session.rollback()
        return jsonify({"error": "Internal server error"}), 500

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=app.config["DEBUG"])