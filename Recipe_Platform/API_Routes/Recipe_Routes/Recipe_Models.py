from flask_restx import Namespace, fields, reqparse
from werkzeug.datastructures import FileStorage
from Recipe_Platform.DAL_Models.Recipe import RecipeCategory, DishType

recipe_ns = Namespace('recipes', description='ניהול מתכונים וגלריה')

# רשימות עזר מתוך ה-Enum
CAT_LIST = [c.value for c in RecipeCategory]
DISH_LIST = [d.value for d in DishType]

# --- 1. מודלים לתצוגה (Output Models) ---

# מודל רכיב בודד
ingredient_model = recipe_ns.model('Ingredient', {
    'name': fields.String(description='שם הרכיב'),
    'amount': fields.Float(description='כמות'),
    'unit': fields.String(description='יחידת מידה')
})

# מודל מתכון מלא
recipe_output_model = recipe_ns.model('RecipeOutput', {
    'id': fields.Integer(),
    'name': fields.String(),
    'description': fields.String(),
    'instructions': fields.String(),
    'prep_time_minutes': fields.Integer(),
    'category': fields.String(),
    'dish_type': fields.String(),
    'image_path': fields.String(),
    'variation_paths': fields.String(),
    'user_id': fields.Integer(),
    'ingredients': fields.List(fields.Nested(ingredient_model)),
    'score': fields.Float(description='אחוז התאמה למצרכים'),
    'rating': fields.Float(description='ממוצע דירוגים'),
    'rating_count': fields.Integer(description='כמות מדרגים'),
    'weighted_score': fields.Float(description='ציון פופולריות משוקלל'),
    'missing_ingredients': fields.List(fields.Nested(ingredient_model))
})

# מודל גלריה (תגובה עוטפת)
gallery_response_model = recipe_ns.model('GalleryResponse', {
    'success': fields.Boolean(),
    'recipes': fields.List(fields.Nested(recipe_output_model)),
    'meta': fields.Raw(description='מידע על עמודים וכמות פריטים')
})

# מודל הודעה פשוטה (עבור מחיקות/עדכונים)
message_model = recipe_ns.model('SimpleMessage', {
    'success': fields.Boolean(),
    'message': fields.String()
})


# --- 2. פארסרים לקלט (Parsers) ---

def get_recipe_parsers():
    """פונקציה שמחזירה את כל הפארסרים הנדרשים ל-Routes"""
    # א. פארסר ליצירת מתכון (POST)
    recipe_parser = reqparse.RequestParser()
    recipe_parser.add_argument('image', type=FileStorage, location='files', required=True, help='קובץ תמונה חובה')
    recipe_parser.add_argument('name', type=str, required=True, location='form', help='שם המתכון חובה')
    recipe_parser.add_argument('ingredients', type=str, required=True, location='form',
                               help='JSON: [{"name":"","amount":,"unit":""}]')
    recipe_parser.add_argument('category', type=str, choices=CAT_LIST, required=True, location='form')
    recipe_parser.add_argument('dish_type', type=str, choices=DISH_LIST, required=True, location='form')
    recipe_parser.add_argument('description', type=str, location='form')
    recipe_parser.add_argument('instructions', type=str, location='form')
    recipe_parser.add_argument('prep_time_minutes', type=int, location='form')

    # ב. פארסר לעדכון מתכון (PUT) - מבוסס על היצירה אבל הכל אופציונלי
    update_recipe_parser = recipe_parser.copy()
    for arg in update_recipe_parser.args:
        arg.required = False  # הופך את כל השדות ללא חובה בעדכון

    # ג. פארסר לחיפוש (GET)
    search_parser = reqparse.RequestParser()
    search_parser.add_argument('ingredients', type=str, location='args', help='JSON search')
    search_parser.add_argument('sort_by', type=str, choices=('score', 'prep_time'), default='score', location='args')
    search_parser.add_argument('category', type=str, choices=CAT_LIST, location='args')
    search_parser.add_argument('dish_type', type=str, choices=DISH_LIST, location='args')
    search_parser.add_argument('page', type=int, default=1, location='args')
    search_parser.add_argument('per_page', type=int, default=10, location='args')
    search_parser.add_argument('min_rating', type=float, default=0, location='args')
    search_parser.add_argument('max_rating', type=float, default=5, location='args')

    return recipe_parser, update_recipe_parser, search_parser