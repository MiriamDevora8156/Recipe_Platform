from flask_restx import Namespace, fields

# הגדרת ה-Namespace למערכת הדירוגים
rating_ns = Namespace('ratings', description='מערכת דירוג ותגובות מקצועית כולל ממשק ניהול')

# מודל קלט לדירוג - מה שהאנגולר שולח ב-POST
rating_input = rating_ns.model('RatingInput', {
    'recipe_id': fields.Integer(required=True, description="מזהה ייחודי של המתכון"),
    'score': fields.Float(required=True, min=1, max=5, description="ציון כוכבים (1-5)"),
    'comment': fields.String(description="תגובת טקסט חופשית")
})

# מודל פלט למבשלים מצטיינים - לצורך הצגה יפה ב-Swagger/Admin
top_uploader_model = rating_ns.model('TopUploader', {
    'user_id': fields.Integer(description="מזהה המשתמש"),
    'username': fields.String(description="שם המשתמש"),
    'avg_score': fields.Float(description="ציון ממוצע של כל מתכוניו"),
    'recipes_count': fields.Integer(description="כמות מתכונים שהעלה")
})
