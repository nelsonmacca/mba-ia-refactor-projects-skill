import logging
from datetime import datetime, timezone
from flask import Flask
from flask_cors import CORS
from database import db
from extensions import bcrypt, jwt
from config import SECRET_KEY, DATABASE_URI, JWT_SECRET_KEY, DEBUG, PORT
from routes.task_routes import task_bp
from routes.user_routes import user_bp
from routes.report_routes import report_bp
from routes.category_routes import category_bp

logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(name)s %(message)s')

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI']        = DATABASE_URI
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SECRET_KEY']                     = SECRET_KEY
app.config['JWT_SECRET_KEY']                 = JWT_SECRET_KEY

CORS(app)
db.init_app(app)
bcrypt.init_app(app)
jwt.init_app(app)

app.register_blueprint(task_bp)
app.register_blueprint(user_bp)
app.register_blueprint(report_bp)
app.register_blueprint(category_bp)


@app.route('/health')
def health():
    return {'status': 'ok', 'timestamp': str(datetime.now(timezone.utc))}


@app.route('/')
def index():
    return {'message': 'Task Manager API', 'version': '1.0'}


with app.app_context():
    db.create_all()

if __name__ == '__main__':
    app.run(debug=DEBUG, host='0.0.0.0', port=PORT)
