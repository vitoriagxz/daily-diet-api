import os
from datetime import datetime

from flask import Flask, jsonify, request
from flask_login import (LoginManager, current_user, login_required,
                         login_user, logout_user)

from database import db
from models import Meal, User


def create_app(config=None):
    app = Flask(__name__)
    app.config["SECRET_KEY"] = "chave-de-desenvolvimento"
    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///diet.db"
    if config:
        app.config.update(config)

    db.init_app(app)
    login_manager = LoginManager(app)

    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id))

    @login_manager.unauthorized_handler
    def unauthorized():
        return jsonify({"error": "Não autenticado"}), 401

    with app.app_context():
        db.create_all()

    # ---------- helpers ----------
    def parse_meal_payload(data, partial=False):
        """Valida o corpo da requisição. Retorna (campos, erro)."""
        fields = {}
        required = ["name", "eaten_at", "on_diet"]
        if not partial:
            missing = [f for f in required if f not in data]
            if missing:
                return None, f"Campos obrigatórios ausentes: {', '.join(missing)}"
        if "name" in data:
            if not isinstance(data["name"], str) or not data["name"].strip():
                return None, "'name' deve ser um texto não vazio"
            fields["name"] = data["name"].strip()
        if "description" in data:
            fields["description"] = str(data["description"] or "")
        if "eaten_at" in data:
            try:
                fields["eaten_at"] = datetime.fromisoformat(data["eaten_at"])
            except (ValueError, TypeError):
                return None, "'eaten_at' deve estar em ISO 8601 (ex: 2026-12-05T12:30:00)"
        if "on_diet" in data:
            if not isinstance(data["on_diet"], bool):
                return None, "'on_diet' deve ser true ou false"
            fields["on_diet"] = data["on_diet"]
        return fields, None

    def get_own_meal(meal_id):
        return Meal.query.filter_by(id=meal_id, user_id=current_user.id).first()

    # ---------- auth ----------
    @app.post("/register")
    def register():
        data = request.get_json(silent=True) or {}
        username, password = data.get("username"), data.get("password")
        if not username or not password:
            return jsonify({"error": "'username' e 'password' são obrigatórios"}), 400
        if User.query.filter_by(username=username).first():
            return jsonify({"error": "Usuário já existe"}), 409
        user = User(username=username)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        return jsonify({"message": "Usuário criado", "id": user.id}), 201

    @app.post("/login")
    def login():
        data = request.get_json(silent=True) or {}
        user = User.query.filter_by(username=data.get("username")).first()
        if not user or not user.check_password(data.get("password", "")):
            return jsonify({"error": "Credenciais inválidas"}), 401
        login_user(user)
        return jsonify({"message": "Login realizado"})

    @app.get("/logout")
    @login_required
    def logout():
        logout_user()
        return jsonify({"message": "Logout realizado"})

    # ---------- refeições ----------
    @app.post("/meals")
    @login_required
    def create_meal():
        fields, error = parse_meal_payload(request.get_json(silent=True) or {})
        if error:
            return jsonify({"error": error}), 400
        meal = Meal(user_id=current_user.id, **fields)
        db.session.add(meal)
        db.session.commit()
        return jsonify(meal.to_dict()), 201

    @app.get("/meals")
    @login_required
    def list_meals():
        meals = (Meal.query.filter_by(user_id=current_user.id)
                 .order_by(Meal.eaten_at.desc()).all())
        return jsonify([m.to_dict() for m in meals])

    @app.get("/meals/<int:meal_id>")
    @login_required
    def get_meal(meal_id):
        meal = get_own_meal(meal_id)
        if not meal:
            return jsonify({"error": "Refeição não encontrada"}), 404
        return jsonify(meal.to_dict())

    @app.put("/meals/<int:meal_id>")
    @login_required
    def update_meal(meal_id):
        meal = get_own_meal(meal_id)
        if not meal:
            return jsonify({"error": "Refeição não encontrada"}), 404
        fields, error = parse_meal_payload(request.get_json(silent=True) or {}, partial=True)
        if error:
            return jsonify({"error": error}), 400
        for key, value in fields.items():
            setattr(meal, key, value)
        db.session.commit()
        return jsonify(meal.to_dict())

    @app.delete("/meals/<int:meal_id>")
    @login_required
    def delete_meal(meal_id):
        meal = get_own_meal(meal_id)
        if not meal:
            return jsonify({"error": "Refeição não encontrada"}), 404
        db.session.delete(meal)
        db.session.commit()
        return jsonify({"message": "Refeição removida"})

    # ---------- métricas ----------
    @app.get("/meals/metrics")
    @login_required
    def metrics():
        meals = (Meal.query.filter_by(user_id=current_user.id)
                 .order_by(Meal.eaten_at.asc()).all())
        on = sum(1 for m in meals if m.on_diet)
        best = current = 0
        for m in meals:
            current = current + 1 if m.on_diet else 0
            best = max(best, current)
        return jsonify({
            "total_meals": len(meals),
            "on_diet": on,
            "off_diet": len(meals) - on,
            "best_on_diet_streak": best,
        })

    return app


if __name__ == "__main__":
    create_app().run(debug=True)
