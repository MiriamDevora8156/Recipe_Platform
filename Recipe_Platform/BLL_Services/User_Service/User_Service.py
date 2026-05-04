# ניהול פרופיל אישי
import bcrypt
from datetime import datetime
from flask_jwt_extended import get_jwt_identity
from marshmallow import fields
from Recipe_Platform.DAL_Models.Data_Base import db
from Recipe_Platform.DAL_Models.User import User

def get_current_user():
    """שולפת את אובייקט המשתמש הנוכחי מתוך בסיס הנתונים לפי הזהות המוצפנת ב-Token."""
    try:
        identity = get_jwt_identity()
        if identity:
            return db.session.get(User, int(identity))
    except Exception as e:
        print(f"JWT Identity Error: {e}")
    return None

def request_upgrade_to_uploader():
    """מעדכנת בקשה של משתמש מסוג 'קורא' להפוך ל'מעלה מתכונים' ומסמנת זאת בבסיס הנתונים."""
    user = get_current_user()
    if not user:
        return {'success': False, 'message': 'עליך להיות מחובר.'}

    if user.role != 'READER':
        return {'success': False, 'message': 'רק משתמשים מסוג READER יכולים לבקש שדרוג.'}

    if user.request_role_change:
        return {'success': False, 'message': 'כבר קיימת בקשה ממתינה עבורך.'}

    user.request_role_change = True
    user.save()
    return {'success': True, 'message': 'הבקשה נשלחה למנהל המערכת.'}

def check_ownership(resource_owner_id):
    """בודקת האם למשתמש הנוכחי יש הרשאה לנהל משאב (הוא הבעלים או שהוא מנהל מערכת)."""
    user = get_current_user()
    if not user:
        return False
    # אדמין תמיד רשאי, משתמש רגיל רשאי רק אם ה-ID שלו תואם לבעלים
    return user.role == 'ADMIN' or user.id == resource_owner_id

def update_user_logic(user_id, data):
    """מעדכנת פרטים אישיים של משתמש (שם, כתובת וכו') על בסיס מידע שנשלח מהלקוח."""
    user = db.session.get(User, user_id)
    if not user: return {'success': False, 'message': 'לא נמצא'}

    for field in ['first_name', 'last_name', 'address', 'date_of_birth']:
        if data.get(field):
            setattr(user, field, data[field])
    if 'date_of_birth' in data and data['date_of_birth'] is not None:
        try:
            date_obj = datetime.strptime(data['date_of_birth'], '%Y-%m-%d').date()
            user.date_of_birth = date_obj
        except ValueError:
            return {'success': False, 'message': 'פורמט תאריך לא תקין, השתמש ב-YYYY-MM-DD'}

    user.save()
    return {'success': True}

def change_password_logic(user_id, current_pwd, new_pwd):
    """מבצעת החלפת סיסמה: בודקת סיסמה ישנה, מצפינה את החדשה ושומרת."""
    user = db.session.get(User, user_id)
    if not bcrypt.checkpw(current_pwd.encode('utf-8'), user.password):
        return {'success': False, 'message': 'סיסמה נוכחית שגויה'}

    # הולידציה מתבצעת ב-Schema לפני הקריאה לכאן
    user.password = bcrypt.hashpw(new_pwd.encode('utf-8'), bcrypt.gensalt())
    user.save()
    return {'success': True}

def change_email_logic(user_id, new_email):
    """מבצעת החלפת אימייל: בודקת פורמט תקין, מוודאת שהאימייל לא תפוס ומעדכנת."""
    new_email = new_email.lower().strip()

    # 1. בדיקת תקינות פורמט באמצעות השדה של Marshmallow
    email_field = fields.Email()
    try:
        email_field.deserialize(new_email)
    except:
        return {'success': False, 'message': 'פורמט אימייל לא תקין'}

    # 2. בדיקה אם האימייל תפוס
    existing_user = User.query.filter_by(email=new_email).first()
    if existing_user and existing_user.id != user_id:
        return {'success': False, 'message': 'האימייל הזה כבר נמצא בשימוש'}

    user = db.session.get(User, user_id)
    if user:
        user.email = new_email
        user.save()
        return {'success': True, 'message': 'כתובת האימייל עודכנה בהצלחה'}
    return {'success': False, 'message': 'משתמש לא נמצא'}