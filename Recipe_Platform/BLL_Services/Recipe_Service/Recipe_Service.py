# הלוגיקה העסקית
import json
import os
import shutil
from datetime import datetime
from fuzzywuzzy import fuzz
from sqlalchemy import select, delete, update
from sqlalchemy.orm import joinedload

from Recipe_Platform.DAL_Models.Data_Base import db
from Recipe_Platform.DAL_Models.Recipe import Recipe, RecipeCategory, DishType
from Recipe_Platform.DAL_Models.Ingredient_Entry import IngredientEntry

# ייבוא מה-Utils וה-Image
from Recipe_Platform.BLL_Services.Recipe_Service.Utils_Service import get_standard_name, normalize_amount, \
    normalize_ingredient_name, UNIT_CONVERSIONS, get_english_name
from Recipe_Platform.BLL_Services.Recipe_Service.Image_Service import process_and_save_image, UPLOAD_FOLDER


def get_recipes_by_category(category_name):
    """שולפת מתכונים לפי קטגוריה (Enum)."""
    if not category_name: return db.session.scalars(select(Recipe).filter_by(is_deleted=False)).all()
    try:
        cat_enum = next(i for i in RecipeCategory if i.value == category_name)
        return db.session.scalars(select(Recipe).filter_by(category=cat_enum, is_deleted=False)).all()
    except:
        return []


def calculate_recipe_score(user_ingredients, recipe):
    """אלגוריתם התאמה חכמה: חישוב רמת דיוק וזיהוי חוסרים"""
    total_recipe_ingredients = len(recipe.ingredients)
    if total_recipe_ingredients == 0: return 0, []

    matched_count = 0
    missing_ingredients = []

    for recipe_ing in recipe.ingredients:
        # 1. המרת דרישת המתכון לגרמים/יחידות (למשל: 250 גרם)
        r_grams, _ = normalize_amount(recipe_ing.amount, recipe_ing.unit)

        found = False
        current_user_grams = 0

        for user_ing in user_ingredients:
            # 1. נרמול שם המשתמש (מגיע מה-JSON של החיפוש - עברית)
            u_name_raw = user_ing.get('name', '')
            # הפיכה לשם סטנדרטי (עברית נקייה) ואז ניקוי שורשים
            u_standard = get_standard_name(u_name_raw)
            u_name_clean = normalize_ingredient_name(u_standard)

            # 2. נרמול שם המתכון (מגיע מה-DB - כנראה אנגלית!)
            # כאן הקסם: get_standard_name יהפוך את 'oil' חזרה ל'שמן'
            r_standard = get_standard_name(recipe_ing.name)
            r_name_clean = normalize_ingredient_name(r_standard)

            # 3. פירוק למילים לבדיקת חפיפה
            u_words = set(u_name_clean.split())
            r_words = set(r_name_clean.split())

            # א. בדיקת הכלה ישירה
            direct_match = (u_name_clean in r_name_clean) or (r_name_clean in u_name_clean)
            is_contained = r_words.issubset(u_words) or u_words.issubset(r_words)
            # ב. בדיקת חפיפת מילים (עבור מילים הפוכות)
            common_words = u_words.intersection(r_words)

            # ג. מניעת mismatch (למשל שמן זית מול שמן קנולה)
            is_mismatch = False
            if common_words and not is_contained:
                is_mismatch = True

            # ד. בדיקת Fuzzy (למקרה של שגיאות כתיב באנגלית/עברית)
            # נשתמש בשמות הגולמיים כדי לתת ל-Fuzzy לעבוד על המקור
            u_name_en = get_english_name(u_name_raw)
            r_name_en = recipe_ing.name.lower().strip()  # זה כבר אנגלית מה-DB
            fuzzy_score = fuzz.token_sort_ratio(u_name_en, r_name_en)

            # if u_name_en == r_name_en or fuzz.ratio(u_name_en, r_name_en) > 85:
            #     matched_count += 1
            #     found = True
            #     break

            # תנאי ההתאמה הסופי
            if (direct_match or is_contained or fuzzy_score > 80) and not is_mismatch:
                u_amt = float(user_ing.get('amount', 0))
                u_unit = user_ing.get('unit', '')
                user_converted_grams, _ = normalize_amount(u_amt, u_unit)

                current_user_grams = user_converted_grams
                found = True
                break

        # 3. חישוב הציון והחוסרים
        if found:
            # אם יש למשתמש מספיק או יותר (למשל 360 גרם כשיש צורך ב-250)
            if current_user_grams >= r_grams:
                matched_count += 1
            else:
                # אם יש חוסר - הציון הוא חלקי (למשל יש לי 100 מתוך 200, זה חצי מצרך)
                matched_count += (current_user_grams / r_grams)

                # חישוב חוסר מדויק: (דרישת מתכון בגרמים) פחות (מה שיש למשתמש בגרמים)
                diff_grams = r_grams - current_user_grams

                # החזרה ליחידת המידה של המתכון לצורך תצוגה
                factor = UNIT_CONVERSIONS.get(recipe_ing.unit.lower(), [1])[0]
                display_missing_amt = round(diff_grams / factor, 2)

                missing_ingredients.append({
                    "name": get_standard_name(recipe_ing.name),
                    "amount": display_missing_amt,
                    "unit": get_standard_name(recipe_ing.unit)
                })
        else:
            # מצרך שלא נמצא בכלל
            missing_ingredients.append({
                "name": get_standard_name(recipe_ing.name),
                "amount": recipe_ing.amount,
                "unit": get_standard_name(recipe_ing.unit)
            })

    # חישוב הציון הסופי באחוזים
    final_score = round((matched_count / total_recipe_ingredients) * 100, 2)
    return min(final_score, 100), missing_ingredients

def calculate_weighted_score(avg_rating, num_votes, global_avg_rating, min_votes_threshold=5):
    """מחשבת דירוג משוקלל (Bayesian) כדי לתת עדיפות למתכונים עם הרבה דירוגים חיוביים."""
    return (num_votes / (num_votes + min_votes_threshold) * avg_rating) + \
        (min_votes_threshold / (num_votes + min_votes_threshold) * global_avg_rating)


def get_recipe_gallery(user_search_json, sort_by='score', category_filter=None,
                       dish_type_filter=None, min_rating=0, max_rating=5, page=1, per_page=10):
    """לוגיקת גלריה וחיפוש חכם (השילוב המנצח)"""
    # הבטחת ערכים תקינים (בין 0 ל-5)
    clean_min = max(0.0, min(float(min_rating or 0), 5.0))
    clean_max = max(0.0, min(float(max_rating or 5), 5.0))

    # 2. סינון ראשוני ב-DB (כעת זה מחוץ ל-IF הקודם)
    query = select(Recipe).where(Recipe.is_deleted == False)

    if category_filter:
        try:
            cat_enum = next(item for item in RecipeCategory if item.value == category_filter)
            query = query.filter(Recipe.category == cat_enum)
        except StopIteration:
            pass

    if dish_type_filter:
        try:
            dish_enum = next(item for item in DishType if item.value == dish_type_filter)
            query = query.filter(Recipe.dish_type == dish_enum)
        except StopIteration:
            pass

    query = query.filter(Recipe.average_rating >= clean_min,
                         Recipe.average_rating <= clean_max)

    # הרצת השאילתה - unique_recipes תמיד יקבל ערך
    recipes = db.session.scalars(query).all()

    all_raw = db.session.scalars(select(Recipe)).all()
    print(f"--- DATABASE CONTENT CHECK: Total rows in table: {len(all_raw)}")
    for r in all_raw:
        print(f"--- Recipe ID: {r.id}, Name: {r.name}, Deleted: {r.is_deleted}")
    print(f"DEBUG: Found {len(recipes)} active recipes in database file.")

    unique_recipes_map = {r.id: r for r in recipes}
    unique_recipes = list(unique_recipes_map.values())

    # 3. חישוב ציון חכם
    scored_results = []

    # הגנה נוספת למקרה שה-JSON לא תקין או ריק
    user_ingredients_list = []
    if user_search_json and user_search_json != "[]":
        try:
            clean_json = user_search_json.strip()
            user_ingredients_list = json.loads(clean_json)
        except Exception as e:
            print(f"JSON Error: {e}")
            user_ingredients_list = []

    for r in unique_recipes:
        # קריאה אחת בלבד לפונקציה עבור כל מתכון ייחודי
        score, missing_list = calculate_recipe_score(user_ingredients_list, r)  # שימוש ברשימה המקורית
        r.score = score
        r.missing_ingredients = missing_list

        scored_results.append({
            'id': r.id,
            'name': r.name,
            'user_id': r.user_id,
            'category': r.category.value if r.category else None,
            'dish_type': r.dish_type.value if r.dish_type else None,
            'description': r.description,
            'instructions': r.instructions,
            'ingredients': [
                {'name': get_standard_name(ing.name), 'amount': ing.amount, 'unit': get_standard_name(ing.unit)}
                for ing in r.ingredients
            ],
            'score': score,
            'missing_count': len(missing_list),
            'missing_ingredients': [
                {'name': m['name'], 'amount': m['amount'], 'unit': m['unit']}
                for m in missing_list
            ], 'image_path': r.image_path,
            'variation_paths': r.variation_paths,
            'rating': r.average_rating,
            'rating_count': r.rating_count,
            'weighted_score': r.weighted_score,
            'prep_time_minutes': r.prep_time_minutes
        })

    # 4. מיון חכם ודינמי
    if sort_by == 'prep_time':
        # מיון מהקצר לארוך, אם חסר זמן שמים בסוף (999)
        scored_results.sort(key=lambda x: (x.get('prep_time_minutes') or 999))
    elif sort_by == 'score':
        # מיון לפי הציון הגבוה ביותר
        scored_results.sort(key=lambda x: (-x['score'], x['missing_count']))
    else:
        # ברירת מחדל: שילוב של ציון וזמן
        scored_results.sort(key=lambda x: (-x['score'], x['missing_count'], x.get('prep_time_minutes') or 999))

    # 5. דפדוף
    total_items = len(scored_results)
    start = (page - 1) * per_page
    paginated_recipes = scored_results[start:start + per_page]

    # החזרת מילון (Dictionary) - זה מה שה-Route מצפה לקבל
    return {
        'success': True,
        'recipes': paginated_recipes,
        'meta': {
            'total_items': total_items,
            'total_pages': (total_items + per_page - 1) // per_page,
            'current_page': page
        }
    }

def add_recipe(user_id, data, image_file):
    """יוצרת מתכון חדש ב-DB, מעבדת תמונה ושומרת נתונים בצורה סטנדרטית (אנגלית ללוגיקה)."""

    # 1. נירמול קטגוריה וסוג מנה (ה-Enum של המערכת צריך להכיל ערכים קבועים)
    raw_category = data.get('category')
    try:
        category_enum = next(item for item in RecipeCategory if item.value == raw_category)
    except StopIteration:
        return {'success': False, 'message': f'קטגוריה "{raw_category}" אינה תקינה'}

    raw_dish_type = data.get('dish_type')
    try:
        dish_type_enum = next(item for item in DishType if item.value == raw_dish_type)
    except StopIteration:
        return {'success': False, 'message': f'סוג מנה "{raw_dish_type}" אינו תקין'}

    try:
        # 2. יצירת המתכון - שדות התוכן נשארים במקור (עברית)
        new_recipe = Recipe(
            name=data.get('name', '').strip().strip('"'),
            description=data.get('description', '').strip().strip('"'),
            instructions=data.get('instructions', '').strip().strip('"'),
            category=category_enum,
            dish_type=dish_type_enum,
            prep_time_minutes=int(data.get('prep_time_minutes')) if data.get('prep_time_minutes') else None,
            user_id=user_id
        )

        db.session.add(new_recipe)
        db.session.flush()

        # 3. טיפול בתמונה
        if image_file:
            orig, vars_json = process_and_save_image(image_file, user_id, new_recipe.id)
            new_recipe.image_path, new_recipe.variation_paths = orig, vars_json

        # 4. נירמול רכיבים (החלק הקריטי למקצועיות)
        ingredients_list = json.loads(data.get('ingredients', '[]'))
        for item in ingredients_list:
            # א. תרגום שם הרכיב לאנגלית (לצורך חיפוש)
            raw_name = item.get('name', '').strip()
            english_name = get_english_name(raw_name)

            # ב. תרגום יחידת המידה לאנגלית (לצורך חישובי כמות)
            raw_unit = item.get('unit', '').strip()
            english_unit = get_english_name(raw_unit, is_unit=True)

            db.session.add(IngredientEntry(
                name=english_name,
                amount=float(item.get('amount', 0)),
                unit=english_unit,  # נשמר כ-cup, g, ml וכו'
                recipe_id=new_recipe.id
            ))

        db.session.commit()
        return {'success': True, 'recipe_id': new_recipe.id}
    except Exception as e:
        db.session.rollback()
        return {'success': False, 'message': str(e)}


def get_recipe(recipe_id):
    """שליפת מתכון ספציפי כולל הרכיבים שלו"""
    try:
        recipe = db.session.get(
            Recipe,
            recipe_id,
            options=[joinedload(Recipe.ingredients)]
        )
        if not recipe:
            return {'success': False, 'message': 'Recipe not found'}

        return {
            'success': True,
            'recipe': {
                'id': recipe.id,
                'name': recipe.name,
                'description': recipe.description,
                'instructions': recipe.instructions,
                'category': recipe.category.value if recipe.category else None,
                'dish_type': recipe.dish_type.value if recipe.dish_type else None,
                'prep_time_minutes': recipe.prep_time_minutes,
                'image_path': recipe.image_path,
                'variation_paths': recipe.variation_paths,
                'user_id': recipe.user_id,
                'ingredients': [
                    {
                        'name': get_standard_name(ing.name),  # המרה מאנגלית (DB) לעברית (תצוגה)
                        'amount': ing.amount,
                        'unit': get_standard_name(ing.unit)  # המרה גם ליחידה
                    } for ing in recipe.ingredients
                ]
            }
        }
    except Exception as e:
        return {'success': False, 'message': str(e)}


def update_recipe_logic(recipe_id, current_user, data, image_file=None):
    """מעדכנת פרטי מתכון קיים, כולל החלפת תמונה ועדכון מרכיבים (עם תרגום לאנגלית)."""
    try:
        recipe = db.session.get(Recipe, recipe_id)
        if not recipe:
            return {'success': False, 'message': 'מתכון לא נמצא'}, 404

        if current_user.role.upper() != 'ADMIN' and recipe.user_id != current_user.id:
            return {'success': False, 'message': 'אין לך הרשאה לעדכן מתכון זה'}, 403

        # 1. עדכון שדות טקסט
        if data.get('name'): recipe.name = data.get('name').strip().strip('"')
        if data.get('description'): recipe.description = data.get('description').strip().strip('"')
        if data.get('instructions'): recipe.instructions = data.get('instructions').strip().strip('"')
        if data.get('prep_time_minutes'): recipe.prep_time_minutes = int(data.get('prep_time_minutes'))

        # 2. עדכון קטגוריות
        if data.get('category'):
            try:
                recipe.category = next(i for i in RecipeCategory if i.value == data.get('category'))
            except StopIteration:
                pass

        if data.get('dish_type'):
            try:
                recipe.dish_type = next(i for i in DishType if i.value == data.get('dish_type'))
            except StopIteration:
                pass

        # 3. עדכון תמונה (נשאר ללא שינוי)
        if image_file:
            recipe_folder = os.path.join(UPLOAD_FOLDER, f"user_{recipe.user_id}", f"recipe_{recipe.id}")
            if os.path.exists(recipe_folder):
                for filename in os.listdir(recipe_folder):
                    try:
                        os.unlink(os.path.join(recipe_folder, filename))
                    except:
                        pass

            orig, vars_json = process_and_save_image(image_file, recipe.user_id, recipe.id)
            recipe.image_path, recipe.variation_paths = orig, vars_json

        # --- החלק החדש והקריטי: עדכון מרכיבים ---
        if 'ingredients' in data:
            try:
                # א. מחיקת המרכיבים הישנים
                db.session.execute(delete(IngredientEntry).where(IngredientEntry.recipe_id == recipe.id))

                # ב. הוספת החדשים (תוך תרגום לאנגלית!)
                new_ingredients = json.loads(data['ingredients'])
                for item in new_ingredients:
                    english_name = get_english_name(item.get('name', ''))
                    english_unit = get_english_name(item.get('unit', ''), is_unit=True)

                    db.session.add(IngredientEntry(
                        name=english_name,
                        amount=float(item.get('amount', 0)),
                        unit=english_unit,
                        recipe_id=recipe.id
                    ))
            except Exception as e:
                print(f"Error updating ingredients: {e}")

        recipe.save()
        return {'success': True, 'message': 'המתכון עודכן בהצלחה'}, 200

    except Exception as e:
        db.session.rollback()
        return {'success': False, 'message': str(e)}, 500


def restore_recipe_from_archive(recipe_id):
    """החזרת מתכון מהארכיון לסטטוס פעיל."""
    recipe = db.session.get(Recipe, recipe_id)
    if recipe and recipe.is_deleted:
        recipe.is_deleted = False
        recipe.deleted_at = None
        recipe.save()
        return True
    return False


def get_archived_recipes():
    """שליפת כל המתכונים שנמחקו (נמצאים בארכיון)."""
    return db.session.scalars(select(Recipe).where(Recipe.is_deleted == True)).all()


def archive_recipe(recipe_id, user_id, is_admin=False):
    """העברה לארכיון (Soft Delete) - עדכון שדה בלבד ללא מחיקה פיזית"""
    try:
        recipe = db.session.get(Recipe, recipe_id)
        if not recipe:
            return False
        if is_admin or int(recipe.user_id) == int(user_id):
            recipe.is_deleted = True
            recipe.deleted_at = datetime.utcnow()
            recipe.save()
            return True

        return False
    except Exception as e:
        db.session.rollback()
        print(f"Error archiving recipe: {e}")
        return False


def permanent_delete_recipe(recipe_id, user_id, is_admin=False):
    """מוחקת מתכון לצמיתות ממסד הנתונים ומוחקת פיזית את כל התמונות שלו מהדיסק."""
    recipe = db.session.get(Recipe, recipe_id)
    if not recipe:
        return False

    if is_admin or int(recipe.user_id) == int(user_id):
        # 1. מחיקת תמונות מהדיסק
        recipe_folder = os.path.join(UPLOAD_FOLDER, f"user_{recipe.user_id}", f"recipe_{recipe.id}")
        if os.path.exists(recipe_folder):
            shutil.rmtree(recipe_folder)

        # 2. מחיקה מה-DB
        recipe.delete()
        return True
    return False


def get_user_recipes(user_id):
    """ שליפת כל המתכונים הפעילים של משתמש ספציפי עם תרגום לעברית."""
    try:
        stmt = select(Recipe).options(joinedload(Recipe.ingredients)).where(
            Recipe.user_id == user_id,
            Recipe.is_deleted == False
        )
        recipes = db.session.scalars(stmt).unique().all()

        formatted_recipes = []
        for r in recipes:
            formatted_recipes.append({
                'id': r.id,
                'name': r.name,
                'category': r.category.value if r.category else None,
                'dish_type': r.dish_type.value if r.dish_type else None,
                'ingredients': [
                    {
                        'name': get_standard_name(ing.name),
                        'amount': ing.amount,
                        'unit': get_standard_name(ing.unit)
                    } for ing in r.ingredients
                ],
                'image_path': r.image_path,
                'rating': r.average_rating
            })
        return formatted_recipes  # מחזיר רשימה מתורגמת
    except Exception as e:
        print(f"Error fetching user recipes: {e}")
        return []
