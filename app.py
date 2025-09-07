import os
from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.orm import DeclarativeBase
from werkzeug.middleware.proxy_fix import ProxyFix
from werkzeug.security import generate_password_hash
import logging

from models.model import create_models

from controllers.admin import admin_bp
from controllers.user import user_bp


logging.basicConfig(level=logging.DEBUG)

class Base(DeclarativeBase):
    pass
 
db = SQLAlchemy(model_class=Base)

app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "dev-secret-key-change-in-production")
app.wsgi_app = ProxyFix(app.wsgi_app, x_proto=1, x_host=1)

# database
app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get("DATABASE_URL", "sqlite:///parking.db")
app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {
    "pool_recycle": 300,
    "pool_pre_ping": True,
}

db.init_app(app)

# models
with app.app_context():
    User, ParkingLot, ParkingSpot, Booking = create_models(db)
    
    globals()['User'] = User
    globals()['ParkingLot'] = ParkingLot  
    globals()['ParkingSpot'] = ParkingSpot
    globals()['Booking'] = Booking


# blueprint 
app.register_blueprint(admin_bp, url_prefix='/admin')
app.register_blueprint(user_bp, url_prefix='/user')

@app.route('/')
def index():
    """Main login page"""
    return render_template('login.html')

@app.route('/register')
def register():
    """User registration page"""
    return render_template('register.html')

@app.route('/logout')
def logout():
    """Logout functionality"""
    session.clear()
    flash('You have been logged out successfully.', 'success')
    return redirect(url_for('index'))

def init_admin_user():
    """Initialize admin user if not exists"""
    admin = User.query.filter_by(email='admin@parking.com').first()
    if not admin:
        admin = User(
            email='admin@parking.com',
            password=generate_password_hash('admin123'),
            fullname='System Administrator',
            address='Admin Office',
            pin_code='000000',
            is_admin=True
        )
        db.session.add(admin)
        db.session.commit()
        print("Admin user created: admin@parking.com / admin123")

with app.app_context():
    db.create_all()
    init_admin_user()

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)