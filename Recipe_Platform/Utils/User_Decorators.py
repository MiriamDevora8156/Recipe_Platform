from functools import wraps
from flask import g
from flask_jwt_extended import verify_jwt_in_request, get_jwt_identity
from Recipe_Platform.DAL_Models.Data_Base import db
from Recipe_Platform.DAL_Models.User import User

def login_required(f):
    """
    דקורטור משודרג המשתמש ב-JWT.
    מבטיח שהמשתמש מחובר ומטעין את האובייקט שלו ל-g.current_user.
    """
    @wraps(f)
    def decorated_function(*args, **kwargs):
        try:
            # אימות הטוקן שמגיע מה-Angular
            verify_jwt_in_request() # מאמת את הטוקן שנשלח בבקשה
            user_id = get_jwt_identity() #מקבל את מזהה המשתמש מהטוקן

            # שליפת המשתמש ממסד הנתונים
            user = db.session.get(User, int(user_id))
            if not user:
                return {'message': 'User not found.'}, 401

            # שמירת המשתמש בתוך אובייקט ה-Context של Flask לשימוש ב-Routes
            g.current_user = user

        except Exception as e:
            return {'message': 'Authorization required: Invalid or missing token.'}, 401

        return f(*args, **kwargs)

    return decorated_function

def role_required(required_role):
    """
    דקורטור לניהול הרשאות מבוסס תפקידים (RBAC).
    מותאם לעבודה עם Swagger/Flask-RESTX - מחזיר מילון במקום Response object.
    """
    def decorator(f):
        @wraps(f)
        @login_required
        def decorated_function(*args, **kwargs):
            user = g.current_user

            ROLE_HIERARCHY = {
                'READER': 1,
                'UPLOADER': 2,
                'ADMIN': 3
            }

            user_role_upper = user.role.upper()
            required_role_upper = required_role.upper()

            user_level = ROLE_HIERARCHY.get(user_role_upper, 0)
            required_level = ROLE_HIERARCHY.get(required_role_upper, 99)

            # בדיקה האם המשתמש ברמת הרשאה מספיקה
            if user_level < required_level:
                # שינוי: החזרת מילון ישיר במקום jsonify
                return {'success': False, 'message': f'Forbidden: You need {required_role} permissions.'}, 403

            # לוגיקה מקורית: בדיקה האם מעלה התוכן מאושר ע"י מנהל
            if required_role_upper == 'UPLOADER' and not user.is_approved_uploader and user_role_upper != 'ADMIN':
                # שינוי: החזרת מילון ישיר במקום jsonify
                return {'success': False, 'message': 'Your uploader account is pending admin approval.'}, 403

            return f(*args, **kwargs)

        return decorated_function

    return decorator