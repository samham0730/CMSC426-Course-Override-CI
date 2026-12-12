import os
from flask import Flask, render_template
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_login import LoginManager
from flask_mail import Mail
from flask_bootstrap import Bootstrap5
from flask_wtf.csrf import CSRFProtect

db = SQLAlchemy()
mail = Mail()
login = LoginManager()

def create_app(config=None):
    app = Flask(__name__)
    app.config.update(SECRET_KEY=os.environ.get('SECRET_KEY') or os.urandom(32), SQLALCHEMY_DATABASE_URI=os.environ.get('DATABASE_URL', 'sqlite:///overrides.db'), MAIL_SERVER=os.environ.get('MAIL_SERVER', 'localhost'), MAIL_PORT=int(os.environ.get('MAIL_PORT', '25')), MAIL_USERNAME=os.environ.get('MAIL_USERNAME'), MAIL_PASSWORD=os.environ.get('MAIL_PASSWORD'), MAIL_USE_TLS=os.environ.get('MAIL_USE_TLS') == '1', MAIL_DEFAULT_SENDER=os.environ.get('MAIL_SENDER', 'noreply@example.com'), MAIL_SUPPRESS_SEND=os.environ.get('MAIL_ENABLED') != '1', OVERRIDE_RECIPIENT=os.environ.get('OVERRIDE_RECIPIENT', 'advisor@example.com'))
    if config:
        app.config.update(config)
    db.init_app(app)
    Migrate(app, db)
    login.init_app(app)
    login.login_view = 'main.signin'
    mail.init_app(app)
    Bootstrap5(app)
    CSRFProtect(app)
    from .models import User
    from .views import main
    app.register_blueprint(main)
    @login.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id))
    @app.errorhandler(404)
    def missing(error):
        return render_template('error.html', code=404, message='Page not found.'), 404
    @app.errorhandler(500)
    def failed(error):
        db.session.rollback()
        return render_template('error.html', code=500, message='Something went wrong.'), 500
    return app
