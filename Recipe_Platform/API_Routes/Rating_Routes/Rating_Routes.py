from flask import request
from flask_restx import Resource
from flask_jwt_extended import jwt_required, get_jwt_identity

# ייבוא לוגיקה עסקית (BLL)
from Recipe_Platform.BLL_Services.Rating_Service import (
    add_or_update_rating_with_comment,
    get_top_uploaders_admin,
    get_uploader_score,
    get_recipe_rating_stats
)

# ייבוא כלים ומודלים (שימי לב - פיצלנו אותם לקובץ נפרד לאחידות)
from Recipe_Platform.Utils.User_Decorators import role_required
from Recipe_Platform.API_Routes.Rating_Routes.Rating_Models import (
    rating_ns, rating_input, top_uploader_model
)


# ==========================================
# 1. ניהול דירוגים למשתמשים
# ==========================================

@rating_ns.route('/rate')
class RateRecipe(Resource):
    @rating_ns.expect(rating_input)
    @jwt_required()
    def post(self):
        """הוספה או עדכון של דירוג ותגובה"""
        user_id = get_jwt_identity()
        data = request.json

        result = add_or_update_rating_with_comment(
            user_id=user_id,
            recipe_id=data['recipe_id'],
            score=data['score'],
            comment=data.get('comment')
        )
        return result, (201 if result.get('success') else 400)


# ==========================================
# 2. סטטיסטיקות ומידע ציבורי
# ==========================================

@rating_ns.route('/uploader-score/<int:uploader_id>')
class UploaderScore(Resource):
    def get(self, uploader_id):
        """ממוצע הדירוגים של מבשל ספציפי"""
        score = get_uploader_score(uploader_id)
        return {'uploader_id': uploader_id, 'average_score': round(score, 2)}, 200


@rating_ns.route('/recipe-stats/<int:recipe_id>')
class RecipeRatingStats(Resource):
    def get(self, recipe_id):
        """סטטיסטיקת דירוגים למתכון (ממוצע וכמות)"""
        stats = get_recipe_rating_stats(recipe_id)
        if not stats:
            return {"success": False, "message": "Recipe not found"}, 404
        return stats, 200


# ==========================================
# 3. ממשק ניהול (Admin Only)
# ==========================================

@rating_ns.route('/admin/top-uploaders')
class AdminTopUploaders(Resource):
    @rating_ns.marshal_list_with(top_uploader_model, mask=None)
    @role_required('ADMIN')  # שינוי חשוב: שימוש ב-Decorator הייעודי שלנו
    def get(self):
        """שליפת המבשלים המצטיינים עבור המנהל"""
        limit = request.args.get('limit', 5, type=int)
        top_uploaders = get_top_uploaders_admin(limit=limit)
        return top_uploaders, 200