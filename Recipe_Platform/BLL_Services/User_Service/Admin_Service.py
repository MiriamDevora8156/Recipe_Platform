# ניהול מערכת (אדמין)
from Recipe_Platform.DAL_Models.Data_Base import db
from Recipe_Platform.DAL_Models.User import User
from Recipe_Platform.DAL_Models.Recipe import Recipe

def get_pending_role_requests():
    """שולפת רשימה של כל המשתמשים שביקשו לשדרג את התפקיד שלהם וממתינים לאישור."""
    pending_users = User.query.filter_by(
        request_role_change=True,
        role='READER',
        is_approved_uploader=False
    ).all()

    return [{
        'id': u.id,
        'email': u.email,
        'name': f"{u.first_name} {u.last_name}"
    } for u in pending_users]

def change_user_role(user_id, new_role):
    """משנה תפקיד של משתמש ספציפי ומעדכן אוטומטית את הרשאות ההעלאה שלו."""
    user = db.session.get(User, user_id)
    if not user:
        return {'success': False, 'message': 'משתמש לא נמצא.'}

    user.role = new_role.upper()
    user.request_role_change = False  # סגירת הבקשה אוטומטית

    # שורה חכמה שקובעת אישור מעלה מתכונים לפי התפקיד החדש
    user.is_approved_uploader = (user.role in ['UPLOADER', 'ADMIN'])

    user.save()
    return {'success': True, 'message': f'המשתמש שודרג ל-{user.role}.'}

def permanent_delete_user(user_id):
    """מוחקת משתמש לצמיתות מבסיס הנתונים, כולל מחיקת כל המתכונים המשויכים אליו."""
    user = db.session.get(User, user_id)
    if user:
        Recipe.query.filter_by(user_id=user_id).delete()
        user.delete() # שימוש ב-delete() החדש ב-BaseModel
        return True
    return False

def get_archived_users():
    """מחזירה רשימה של כל המשתמשים שנמצאים כרגע בארכיון (מחיקה רכה)."""
    return User.query.filter_by(is_deleted=True).all()

def archive_user(user_id_to_archive):
    """מעבירה משתמש לארכיון (is_deleted=True) ומוודאת שמנהל לא מארכב את עצמו."""
    user = db.session.get(User, user_id_to_archive)
    if not user: return False
    if user.role == 'ADMIN':
        active_admins = User.query.filter_by(role='ADMIN', is_deleted=False).count()
        if active_admins <= 1:
            return False

    user.is_deleted = True
    user.save()
    return True

def request_user_deletion(user_id):
    """מסמנת משתמש כמי שביקש להימחק מהמערכת לצמיתות."""
    user = db.session.get(User, user_id)
    if user:
        user.is_deletion_requested = True
        user.save()
        return True
    return False

def get_pending_deletion_requests():
    """מחזירה רשימת משתמשים שביקשו להימחק אך טרם נמחקו סופית על ידי מנהל."""
    return db.session.execute(db.select(User).filter_by(is_deletion_requested=True, is_deleted=False)).scalars().all()

def restore_user_from_archive(user_id):
    """מחזירה משתמש מהארכיון למצב פעיל ומאפסת בקשות מחיקה קודמות."""
    user = db.session.get(User, user_id)
    if user and user.is_deleted:
        user.is_deleted = False
        user.is_deletion_requested = False # איפוס בקשת המחיקה אם הייתה
        user.save()
        return True
    return False

def get_all_users_simple_logic():
    """שליפת רשימת משתמשים בסיסית בלבד - ללא מתכונים (יעיל ומהיר)"""
    users = db.session.execute(db.select(User)).scalars().all()
    return [{
        'id': u.id,
        'email': u.email,
        'name': f"{u.first_name} {u.last_name}",
        'role': u.role
    } for u in users]

