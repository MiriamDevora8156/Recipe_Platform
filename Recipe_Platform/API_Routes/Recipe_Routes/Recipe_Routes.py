from flask import request, g
from flask_restx import Resource
from flask_jwt_extended import jwt_required, get_jwt_identity

# ייבוא לוגיקה עסקית
from Recipe_Platform.BLL_Services.Recipe_Service.Recipe_Service import (
    add_recipe, get_recipe, get_recipe_gallery, update_recipe_logic,
    archive_recipe, permanent_delete_recipe, get_archived_recipes,
    restore_recipe_from_archive, get_user_recipes
)
# ייבוא מודלים וכלים
from Recipe_Platform.Utils.User_Decorators import role_required, login_required
from Recipe_Platform.API_Routes.Recipe_Routes.Recipe_Models import recipe_ns, recipe_output_model, gallery_response_model, get_recipe_parsers

recipe_parser, update_recipe_parser, search_parser = get_recipe_parsers()

# ==========================================
# 1. גלריה וניהול מתכונים כללי
# ==========================================

@recipe_ns.route('/')
class RecipeList(Resource):
    @recipe_ns.expect(search_parser)
    @recipe_ns.marshal_with(gallery_response_model, mask=None)
    def get(self):
        """חיפוש ושליפת גלריית מתכונים"""
        args = search_parser.parse_args()
        search_json = args.pop('ingredients', None)
        category_val = args.pop('category', None)
        dish_val = args.pop('dish_type', None)
        min_r = args.pop('min_rating', 0)
        max_r = args.pop('max_rating', 5)
        return get_recipe_gallery(
            user_search_json=search_json,
            category_filter=category_val,
            dish_type_filter=dish_val,
            min_rating=min_r,
            max_rating=max_r,
            **args
        )

    @recipe_ns.expect(recipe_parser)
    @role_required('UPLOADER')
    def post(self):
        """הוספת מתכון חדש (למבשלי המערכת)"""
        args = recipe_parser.parse_args()
        result = add_recipe(g.current_user.id, request.form, args['image'])
        return result, (201 if result.get('success') else 400)

@recipe_ns.route('/my-recipes')
class UserRecipes(Resource):
    @role_required('UPLOADER')
    @recipe_ns.marshal_list_with(recipe_output_model, mask=None)
    def get(self):
        """שליפת המתכונים האישיים של המשתמש המחובר"""
        return get_user_recipes(get_jwt_identity()), 200

# ==========================================
# 2. פעולות על מתכון ספציפי
# ==========================================

@recipe_ns.route('/<int:recipe_id>')
class RecipeDetail(Resource):
    @recipe_ns.marshal_with(recipe_output_model, mask=None)
    def get(self, recipe_id):
        """צפייה במתכון מלא לפי ID"""
        result = get_recipe(recipe_id)
        if not result.get('success'):
            recipe_ns.abort(404, result.get('message'))
        return result['recipe'], 200

    @login_required
    @recipe_ns.expect(update_recipe_parser)
    def put(self, recipe_id):
        """עדכון מתכון קיים (בעלים או מנהל)"""
        args = update_recipe_parser.parse_args()
        result, status_code = update_recipe_logic(
            recipe_id=recipe_id,
            current_user=g.current_user,
            data=args,
            image_file=args.get('image')
        )
        return result, status_code

    @login_required
    def post(self, recipe_id):
        """מחיקה רכה (העברה לארכיון)"""
        is_admin = g.current_user.role.upper() == 'ADMIN'
        if archive_recipe(recipe_id, g.current_user.id, is_admin):
            return {"success": True, "message": "המתכון הועבר לארכיון"}, 200
        return {"success": False, "message": "פעולה נכשלה או חוסר הרשאה"}, 403

# ==========================================
# 3. ניהול ארכיון (Admin Only)
# ==========================================

@recipe_ns.route('/admin/archived')
class AdminArchivedRecipes(Resource):
    @role_required('ADMIN')
    def get(self):
        """רשימת כל המתכונים המחוקים במערכת"""
        return [{"id": r.id, "name": r.name} for r in get_archived_recipes()], 200

@recipe_ns.route('/admin/restore/<int:recipe_id>')
class AdminRestoreRecipe(Resource):
    @role_required('ADMIN')
    def post(self, recipe_id):
        """שחזור מתכון מהארכיון"""
        if restore_recipe_from_archive(recipe_id):
            return {"success": True, "message": "המתכון שוחזר"}, 200
        return {"success": False, "message": "השחזור נכשל"}, 400

@recipe_ns.route('/admin/permanent-delete/<int:recipe_id>')
class PermanentDeleteRecipe(Resource):
    @role_required('ADMIN')
    def delete(self, recipe_id):
        """מחיקה לצמיתות מהמסד ומהדיסק"""
        if permanent_delete_recipe(recipe_id, get_jwt_identity(), is_admin=True):
            return {"success": True, "message": "נמחק לצמיתות מהשרת"}, 200
        return {"success": False, "message": "המחיקה נכשלה"}, 400