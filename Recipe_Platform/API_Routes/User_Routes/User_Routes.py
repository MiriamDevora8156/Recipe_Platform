from flask import request, g
from flask_restx import Resource
from flask_jwt_extended import jwt_required, get_jwt_identity

# --- 1. ייבוא לוגיקה עסקית (BLL) מחולק לפי קבצים ---

# פונקציות אימות וכניסה
from Recipe_Platform.BLL_Services.User_Service.Auth_Service import (
    register_user, login_user, logout_user
)

# פונקציות ניהול משתמש ופרופיל
from Recipe_Platform.BLL_Services.User_Service.User_Service import (
    get_current_user, update_user_logic, change_password_logic,
    change_email_logic, request_upgrade_to_uploader
)

# פונקציות ניהול אדמין
from Recipe_Platform.BLL_Services.User_Service.Admin_Service import (
    get_pending_role_requests, change_user_role, permanent_delete_user,
    get_archived_users, archive_user, request_user_deletion,
    get_pending_deletion_requests, restore_user_from_archive,
    get_all_users_simple_logic
)

# ייבוא מודלים
from Recipe_Platform.API_Routes.User_Routes.User_Models import (
    user_ns, register_model, login_model, user_output_model,
    change_role_model, get_user_parsers
)
user_update_parser, password_update_parser, email_update_parser = get_user_parsers()

# --- 2. ייבוא כלים ומודלים (Models & Decorators) ---
from Recipe_Platform.Utils.User_Decorators import role_required, login_required

# ==========================================
# קטגוריה 1: ניהול חשבון ואימות (Auth & Identity)
# ==========================================

@user_ns.route('/register')
class RegisterResource(Resource):
    @user_ns.expect(register_model, validate=True)
    def post(self):
        """הרשמת משתמש חדש"""
        result = register_user(request.get_json())
        return result, (201 if result['success'] else 400)

@user_ns.route('/login')
class LoginResource(Resource):
    @user_ns.expect(login_model, validate=True)
    def post(self):
        """התחברות למערכת"""
        data = request.get_json()
        result = login_user(data.get('email'), data.get('password'))
        return result, (200 if result['success'] else 401)

@user_ns.route('/logout')
class LogoutResource(Resource):
    def post(self):
        """התנתקות מהמערכת"""
        return logout_user(), 200

# ==========================================
# קטגוריה 2: פרופיל והגדרות אישיות (Profile & Settings)
# ==========================================

@user_ns.route('/profile')
class UserProfileResource(Resource):
    @jwt_required()
    @login_required
    @user_ns.marshal_with(user_output_model, mask=None)
    def get(self):
        """צפייה בפרטי המשתמש המחובר"""
        user = g.current_user
        if user.role == 'ADMIN':
            user.is_approved_uploader = None
            user.request_role_change = None
        return user, 200

    @login_required
    @user_ns.expect(user_update_parser)
    @user_ns.marshal_with(user_output_model, mask=None)
    def put(self):
        """עדכון פרטי משתמש (שם, כתובת וכו')"""
        args = user_update_parser.parse_args()
        result = update_user_logic(g.current_user.id, args)
        if result.get('success'):
            return g.current_user, 200
        return {"message": "Update failed"}, 400

@user_ns.route('/change-password')
class ChangePasswordResource(Resource):
    @login_required
    @user_ns.expect(password_update_parser)
    def post(self):
        """שינוי סיסמה (דורש סיסמה ישנה)"""
        args = password_update_parser.parse_args()
        result = change_password_logic(g.current_user.id, args['current_password'], args['new_password'])
        return result, (200 if result['success'] else 400)

@user_ns.route('/change-email')
class ChangeEmailResource(Resource):
    @login_required
    @user_ns.expect(email_update_parser)
    def post(self):
        """שינוי כתובת אימייל"""
        args = email_update_parser.parse_args()
        result = change_email_logic(g.current_user.id, args['new_email'])
        return result, (200 if result['success'] else 400)

# ==========================================
# קטגוריה 3: בקשות משתמשים (User Requests)
# ==========================================

@user_ns.route('/request-upgrade')
class RequestUpgradeResource(Resource):
    @login_required
    def post(self):
        """שליחת בקשת שדרוג ל-UPLOADER"""
        result = request_upgrade_to_uploader()
        return result, (200 if result['success'] else 400)


@user_ns.route('/deactivate-account')
class DeactivateSelfResource(Resource):
    @jwt_required()
    @login_required  # מוודא שהמשתמש מחובר
    def post(self):
        """השבתת חשבון עצמית מיידית - מעביר לארכיון"""
        user_id = g.current_user.id
        if archive_user(user_id):
            return {"success": True, "message": "חשבונך הושבת בהצלחה. נותקת מהמערכת."}, 200
        return {"success": False, "message": "לא ניתן להשבית את החשבון (ייתכן שאתה האדמין היחיד)."}, 400

# ==========================================
# קטגוריה 4: ניהול משתמשים - אדמין (Admin: User Management)
# ==========================================

@user_ns.route('/admin/all-users-recipes')
class AdminUsersResource(Resource):
    @role_required('ADMIN')
    def get(self):
        """שליפת כל המשתמשים למנהל"""
        result = get_all_users_simple_logic()
        return result, 200

@user_ns.route('/admin/pending-upgrades')
class PendingUpgradesResource(Resource):
    @role_required('ADMIN')
    def get(self):
        """רשימת בקשות שדרוג ממתינות"""
        users = get_pending_role_requests()
        return users, 200

@user_ns.route('/admin/change-role')
class ChangeRoleResource(Resource):
    @role_required('ADMIN')
    @user_ns.expect(change_role_model, validate=True)
    def post(self):
        """שינוי תפקיד משתמש ידני"""
        data = request.get_json()
        result = change_user_role(data.get('user_id'), data.get('role'))
        return result, (200 if result['success'] else 400)

# ==========================================
# קטגוריה 5: ניהול ארכיון ומחיקות - אדמין (Admin: Archive & Cleanup)
# ==========================================

@user_ns.route('/admin/deletion-requests')
class AdminDeletionRequests(Resource):
    @role_required('ADMIN')
    def get(self):
        """צפייה בבקשות מחיקה ממתינות"""
        requests = get_pending_deletion_requests()
        return [{"id": u.id, "email": u.email, "name": u.first_name} for u in requests], 200

@user_ns.route('/admin/archived-users')
class AdminArchivedUsers(Resource):
    @role_required('ADMIN')
    def get(self):
        """צפייה בכל המשתמשים שבאמצעי חסימה/ארכיון"""
        archived_users = get_archived_users()
        return [{"id": u.id, "email": u.email, "name": f"{u.first_name} {u.last_name}", "role": u.role} for u in archived_users], 200

@user_ns.route('/admin/archive-user/<int:user_id>')
class AdminArchiveUser(Resource):
    @role_required('ADMIN')
    def post(self, user_id):
        """העברת משתמש לארכיון (חסימת גישה)"""
        if archive_user(user_id):
            return {"success": True, "message": "המשתמש הועבר לארכיון"}, 200
        return {"success": False, "message": "פעולה נכשלה או משתמש לא נמצא"}, 400

@user_ns.route('/admin/restore-user/<int:user_id>')
class AdminRestoreUser(Resource):
    @role_required('ADMIN')
    def post(self, user_id):
        """שחזור משתמש מהארכיון למצב פעיל"""
        if restore_user_from_archive(user_id):
            return {"success": True, "message": "המשתמש שוחזר בהצלחה"}, 200
        return {"success": False, "message": "שחזור נכשל"}, 400

@user_ns.route('/admin/permanent-delete/<int:user_to_delete_id>')
class AdminPermanentDelete(Resource):
    @role_required('ADMIN')
    def delete(self, user_to_delete_id):
        """מחיקה סופית ומוחלטת מהמסד"""
        admin_id = get_jwt_identity()
        if int(admin_id) == user_to_delete_id:
            return {"success": False, "message": "מנהל אינו יכול למחוק את עצמו"}, 400

        if permanent_delete_user(user_to_delete_id):
            return {"success": True, "message": "המשתמש נמחק לצמיתות"}, 200
        return {"success": False, "message": "המחיקה נכשלה"}, 400