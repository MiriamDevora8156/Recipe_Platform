import os
from flask import Flask # מייבא את מחלקת Flask, שהיא הבסיס לבניית אפליקציות ווב
from flask_jwt_extended import JWTManager #מייבא את מחלקת JWTManager, המאפשרת ניהול טוקנים מבוססי JWT
from datetime import timedelta
from Recipe_Platform.DAL_Models.Data_Base import db
from Recipe_Platform.API_Routes.Api_Initializer import get_api_blueprint
from flask_migrate import Migrate

# מבנה הבסיס לאפליקציית Flask עם תמיכה ב-JWT ובמסד נתונים.

def create_app():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    custom_instance_path = os.path.join(base_dir, 'instance')
    app = Flask(__name__, instance_path=custom_instance_path)
    migrate = Migrate(app, db)
    os.makedirs(app.instance_path, exist_ok=True)
    app.register_blueprint(get_api_blueprint())

    # נתיב למסד הנתונים
    db_path = os.path.join(app.instance_path, 'DataBase.db')

    # מעדכן את הגדרות האפליקציה, כולל חיבור למסד הנתונים, מפתחות סודיים, ופרמטרים נוספים
    app.config.update(
        SQLALCHEMY_DATABASE_URI=f'sqlite:///{db_path}?timeout=20&check_same_thread=False',
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
        SECRET_KEY='super-secret-key',
        JWT_SECRET_KEY='your_secret_key_here',
        JWT_ACCESS_TOKEN_EXPIRES=timedelta(days=30)
    )

    # אתחול הכלים (פעם אחת בלבד לכל אחד)
    db.init_app(app)
    jwt = JWTManager(app)

    import traceback

    @app.errorhandler(Exception)
    def handle_exception(e):
        # מדפיס את כל ה-Stack Trace לטרמינל שלך (צבע אדום בדרך כלל)
        # זה יגיד לך בדיוק בFאיזו שורה ובאיזה קובץ השגיאה קרתה
        traceback.print_exc()

        # מחזיר תשובה מפורטת ל-Swagger
        response = {
            "success": False,
            "message": str(e),
            "type": e.__class__.__name__
        }

        # אם זו שגיאה של Flask-RestX (כמו שגיאת ולידציה של ה-Parser), נשמור על קוד השגיאה המקורי
        status_code = getattr(e, 'code', 500)
        return response, status_code
    return app

if __name__ == '__main__':
    app = create_app()
    app.run(debug=True)