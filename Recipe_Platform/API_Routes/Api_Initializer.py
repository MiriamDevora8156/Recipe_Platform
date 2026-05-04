import traceback
from flask import Blueprint
from flask_restx import Api

# ייבוא ה-Namespaces
from Recipe_Platform.API_Routes.User_Routes.User_Routes import user_ns
from Recipe_Platform.API_Routes.Recipe_Routes.Recipe_Routes import recipe_ns
from Recipe_Platform.API_Routes.Rating_Routes.Rating_Routes import rating_ns

# 1. הגדרת אבטחה משופרת עבור Swagger
authorizations = {
    'apikey': {
        'type': 'apiKey',
        'in': 'header',
        'name': 'Authorization',
        'description': "Type in the box: **Bearer &lt;your_token&gt;**"
    }
}

# 2. יצירת ה-Blueprint
api_bp = Blueprint('api', __name__, url_prefix='/api')

# 3. יצירת מופע ה-API עם הגדרות אבטחה
api = Api(
    api_bp,
    title="Recipe Platform API",
    version='1.0',
    description='API for managing user authentication and sharing recipes.',
    authorizations=authorizations,
    security='apikey'
)


# --- 4. מנגנון טיפול בשגיאות מפורט (חדש!) ---
@api.errorhandler(Exception)
def handle_exception(e):
    """
    תופס כל שגיאה שקורית ב-API ומחזיר תיאור מפורט ל-Swagger.
    בנוסף, מדפיס את השורה המדויקת לטרמינל.
    """
    # הדפסה לטרמינל (צבע אדום ב-PyCharm) כדי שתדעי בדיוק איפה הבעיה
    traceback.print_exc()

    # חילוץ קוד השגיאה (אם קיים, אם לא - 500)
    code = getattr(e, 'code', 500)

    return {
        "success": False,
        "message": str(e),
        "type": e.__class__.__name__
    }, code


# 5. רישום ה-Namespaces
api.add_namespace(user_ns, path='/auth')
api.add_namespace(recipe_ns, path='/recipes')
api.add_namespace(rating_ns, path='/ratings')


def get_api_blueprint():
    """
    מחזירה את ה-Blueprint המוגמר לשימוש ב-app.py
    """
    return api_bp