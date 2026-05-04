# דירוגים וסטטיסטיקות
from Recipe_Platform.DAL_Models.Data_Base import db
from Recipe_Platform.DAL_Models.Rating import Rating
from Recipe_Platform.DAL_Models.Recipe import Recipe
from Recipe_Platform.DAL_Models.User import User
from sqlalchemy import func


def update_recipe_stats(recipe_id):
    """חישוב ממוצע משוקלל בייסיאני (Bayesian) לדירוג הוגן"""
    recipe = db.session.get(Recipe, recipe_id)
    if not recipe: return

    # שליפת נתונים סטטיסטיים מה-DB
    ratings_stats = db.session.query(
        func.count(Rating.id).label('count'),
        func.avg(Rating.score).label('avg')
    ).filter(Rating.recipe_id == recipe_id).first()

    count = ratings_stats.count or 0
    # שימוש ב-float כדי לאפשר מספרים עשרוניים
    avg = float(ratings_stats.avg) if ratings_stats.avg else 0.0

    if count == 0:
        recipe.average_rating = 0.0
        recipe.rating_count = 0
        recipe.weighted_score = 0.0
    else:
        # נוסחת הדירוג המשוקלל (כמו באמזון/IMDB):
        # m = מספר המדרגים המינימלי שנדרש כדי "להאמין" לממוצע (למשל 5)
        m = 5
        # C = הממוצע הכולל של כל הדירוגים באתר
        global_avg = db.session.query(func.avg(Rating.score)).scalar() or 3.0
        global_avg = float(global_avg)

        # הנוסחה: (v / (v+m) * R) + (m / (v+m) * C)
        weighted = (count / (count + m) * avg) + (m / (count + m) * global_avg)

        # עדכון המתכון - שימי לב לשימוש ב-float
        recipe.average_rating = round(avg, 2)
        recipe.rating_count = count
        recipe.weighted_score = round(weighted, 2)

    db.session.commit()


def add_or_update_rating_with_comment(user_id, recipe_id, score, comment=None):
    """הוספה או עדכון של דירוג עם בדיקה קשיחה למניעת דירוג עצמי"""
    # 1. שליפת המתכון מבסיס הנתונים כדי לדעת מי הבעלים האמיתי שלו
    recipe = db.session.get(Recipe, recipe_id)
    if not recipe:
        return {"success": False, "message": "Recipe not found"}

    # --- שלב הבדיקה הקריטי ---
    # המרה ל-int כדי למנוע השוואה בין מחרוזת למספר
    current_user_id = int(user_id)
    recipe_owner_id = int(recipe.user_id)

    # הדפסה לטרמינל לצורכי ניפוי שגיאות (Debug)
    print(
        f"--- [CHECK] User {current_user_id} is trying to rate Recipe {recipe_id} (Owned by User {recipe_owner_id}) ---")

    if recipe_owner_id == current_user_id:
        print(f"--- [BLOCKED] Self-rating detected for user {current_user_id} ---")
        return {"success": False, "message": "You cannot rate your own recipe"}
    # -----------------------

    # 2. בדיקת תקינות הציון
    try:
        score = float(score)
    except (ValueError, TypeError):
        return {"success": False, "message": "Invalid score format"}

    # 3. חיפוש דירוג קיים של המשתמש למתכון זה
    existing = Rating.query.filter_by(user_id=current_user_id, recipe_id=recipe_id).first()

    if existing:
        # עדכון דירוג ותגובה קיימים
        existing.score = score
        existing.comment = comment
    else:
        # יצירת שורת דירוג חדשה בטבלה
        new_rating = Rating(
            recipe_id=recipe_id,
            user_id=current_user_id,
            score=score,
            comment=comment
        )
        db.session.add(new_rating)

    # 4. שמירה סופית בבסיס הנתונים ועדכון הסטטיסטיקות
    db.session.commit()
    update_recipe_stats(recipe_id)

    return {"success": True}


def get_uploader_score(uploader_id):
    """חישוב הציון הכללי של המבשל (ממוצע כל המתכונים שלו)"""
    recipes = Recipe.query.filter_by(user_id=uploader_id).all()
    if not recipes:
        return 0.0

    # חישוב ממוצע של ממוצעי המתכונים
    valid_ratings = [r.average_rating for r in recipes if r.average_rating > 0]
    if not valid_ratings:
        return 0.0

    return round(sum(valid_ratings) / len(valid_ratings), 2)


def get_top_uploaders_admin(limit=5):
    """שליפת המבשלים המובילים לעמוד הניהול"""
    try:
        # שליפת משתמשים שיש להם לפחות מתכון אחד
        users = db.session.query(User).join(Recipe).distinct().all()

        if not users:
            return []  # החזרת רשימה ריקה במקום מילון

        uploaders = []
        for user in users:
            try:
                score = get_uploader_score(user.id)
                count = Recipe.query.filter_by(user_id=user.id, is_deleted=False).count()

                uploaders.append({
                    'user_id': user.id,
                    'username': f'{user.first_name} {user.last_name}'.strip() or user.email,
                    'avg_score': round(score, 2),
                    'recipes_count': count
                })
            except Exception as inner_e:
                print(f"Error processing user {user.id}: {inner_e}")
                continue

        # מיון לפי הציון הממוצע מהגבוה לנמוך
        uploaders.sort(key=lambda x: x['avg_score'], reverse=True)

        # החזרת הרשימה בלבד (בלי עטיפת ה-success)
        return uploaders[:limit]

    except Exception as e:
        # במקרה של שגיאה קריטית, נדפיס ללוג ונחזיר רשימה ריקה כדי שה-Swagger לא יתרסק
        print(f"CRITICAL ADMIN ERROR: {str(e)}")
        return []


def get_recipe_rating_stats(recipe_id):
    """שליפת ממוצע הדירוגים וכמות המדרגים עבור מתכון ספציפי"""
    recipe = db.session.get(Recipe, recipe_id)
    if not recipe:
        return None  # מחזיר None אם המתכון לא קיים

    return {
        "recipe_id": recipe.id,
        "recipe_name": recipe.name,  # וודאי שבמודל Recipe קוראים לשדה title או name
        "average_rating": recipe.average_rating or 0.0,
        "rating_count": recipe.rating_count or 0,
        "weighted_score": recipe.weighted_score or 0.0
    }