# --- איחוד וייעול מודלים (Swagger) ---
from flask_restx import Namespace, fields


user_ns = Namespace('user', description='ניהול משתמשים והרשאות')

#מטפל במידע שנשלח כ-JSON
# מודל בסיס לשדות משותפים (מונע כפילויות)
base_user_fields = {
    'email': fields.String(required=True, description='אימייל המשתמש'),
    'first_name': fields.String(description='שם פרטי'),
    'last_name': fields.String(description='שם משפחה'),
    'address': fields.String(description='כתובת מגורים'),
    'date_of_birth': fields.Date(description='תאריך לידה (YYYY-MM-DD)')  # פותר את שגיאת ה-JSON
}

# מודל לקלט הרשמה - מוסיף סיסמה
register_model = user_ns.model('RegistrationInput', {
    **base_user_fields,
    'password': fields.String(required=True, description='סיסמה (לפחות 6 תווים)')
})

# מודל לתצוגת משתמש (Output) - מוסיף שדות מערכת ומחסיר סיסמה (אבטחה)
user_output_model = user_ns.model('UserOutput', {
    'id': fields.Integer(description='מזהה משתמש'),
    **base_user_fields,
    'role': fields.String(description='תפקיד במערכת'),
    'is_approved_uploader': fields.Boolean(description='האם מאושר להעלאת מתכונים'),
    'request_role_change': fields.Boolean(description='האם קיימת בקשת שדרוג ממתינה')
})

#מודל לקלט להתחברות - דורש מייל וסיסמה
login_model = user_ns.model('LoginInput', {
    'email': fields.String(required=True, description='אימייל'),
    'password': fields.String(required=True, description='סיסמה')
})

#מודל לשינוי תפקיד במערכת
change_role_model = user_ns.model('ChangeRoleInput', {
    'user_id': fields.Integer(required=True),
    'role': fields.String(required=True, description='UPLOADER / ADMIN / READER')
})

#מטפל בנתונים שמגיעים בדרכים אחרות (כמו Form Data או Query Params)
def get_user_parsers():
    # פארסר לעדכון פרטי משתמש
    user_update_parser = user_ns.parser()
    user_update_parser.add_argument('first_name', type=str, help='שם פרטי')
    user_update_parser.add_argument('last_name', type=str, help='שם משפחה')
    user_update_parser.add_argument('address', type=str, help='כתובת')
    user_update_parser.add_argument('date_of_birth', type=str, help='תאריך לידה (YYYY-MM-DD)')

    password_update_parser = user_ns.parser()
    password_update_parser.add_argument('current_password', type=str, required=True, help='הסיסמה הנוכחית שלך')
    password_update_parser.add_argument('new_password', type=str, required=True, help='הסיסמה החדשה')

    email_update_parser = user_ns.parser()
    email_update_parser.add_argument('new_email', type=str, required=True, help='האימייל החדש')

    return user_update_parser, password_update_parser, email_update_parser
