import os
import re
import json
from fuzzywuzzy import fuzz
from deep_translator import GoogleTranslator
from sqlalchemy import select
from Recipe_Platform.DAL_Models.Data_Base import db
from Recipe_Platform.DAL_Models.Translation import Translation

# הגדרות נתיבים ותשתית
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CACHE_FILE = os.path.join(PROJECT_ROOT, 'Utils', 'translations_cache.json')
translator_to_he = GoogleTranslator(source='auto', target='iw')  # iw = עברית
translator_to_en = GoogleTranslator(source='auto', target='en')  # en = אנגלית

def load_config():
    """טוענת את הגדרות יחידות המידה והתרגומים מה-JSON כדי לחסוך פניות לרשת."""
    print(f"--- DEBUG: Looking for JSON at: {CACHE_FILE}")

    if os.path.exists(CACHE_FILE):
        try:
            with open(CACHE_FILE, 'r', encoding='utf-8') as f:
                data = json.load(f)
                units_count = len(data.get("units", {}))
                print(f"--- SUCCESS: Loaded {units_count} units from JSON.")
                return data
        except Exception as e:
            print(f"--- ERROR: Found file but could not read it: {e}")
    else:
        print(f"--- CRITICAL: File not found! Please check if the file is at: {CACHE_FILE}")

    return {"units": {}, "ingredients": {}}


config_data = load_config()
UNIT_CONVERSIONS = config_data.get("units", {})
translation_cache = config_data.get("ingredients", {})
reverse_cache = {v.lower(): k.lower() for k, v in translation_cache.items()}


def update_json_cache(original, translated, category="ingredients"):
    """מעדכן את קובץ ה-JSON לפי הקטגוריה המתאימה (מוצרים או יחידות)"""
    global translation_cache, UNIT_CONVERSIONS, config_data

    if category == "units":
        # אם זו יחידה, נשמור אותה במבנה של [מכפיל, שם_בתצוגה]
        # ברירת מחדל היא מכפיל 1 (למשל עבור "יחידה")
        if original not in UNIT_CONVERSIONS:
            UNIT_CONVERSIONS[original] = [1, translated]
    else:
        # שמירה כמרכיב רגיל
        if original not in translation_cache:
            translation_cache[original] = translated

    # שמירה פיזית לקובץ (נשאר ללא שינוי)
    try:
        with open(CACHE_FILE, 'w', encoding='utf-8') as f:
            json.dump(config_data, f, ensure_ascii=False, indent=4)
    except Exception as e:
        print(f"Error saving cache: {e}")


def get_standard_name(name):
    """ממירה מונח לעברית תקנית לתצוגה עם תמיכה בשגיאות כתיב (Fuzzy)"""
    if not name: return ""
    name_lower = name.lower().strip()

    # 1. בדיקה ביחידות מידה (JSON) - התאמה מדויקת
    if name_lower in UNIT_CONVERSIONS:
        val = UNIT_CONVERSIONS[name_lower]
        return val[1] if isinstance(val, list) else val

    # 2. בדיקה ב-DB (התאמה מדויקת - הכי מהיר)
    stmt = select(Translation).where(
        (Translation.original_text == name_lower) |
        (Translation.translated_text == name_lower)
    )
    cached = db.session.execute(stmt).scalars().first()

    if cached:
        return cached.translated_text

    # 3. בדיקה במטמון JSON (מצרכים) - התאמה מדויקת
    if name_lower in translation_cache:
        return translation_cache[name_lower]

    # --- שלב חדש: בדיקת דמיון טקסטואלי (Fuzzy Matching 80%) ---
    # בודקים מול מפתחות ה-JSON כדי למצוא משהו דומה מספיק
    best_match = None
    highest_score = 0

    for eng_key, heb_val in translation_cache.items():
        score = fuzz.ratio(name_lower, eng_key)
        if score > 80 and score > highest_score:
            highest_score = score
            best_match = heb_val

    if best_match:
        # שומרים את ההתאמה שמצאנו ב-DB כדי שבפעם הבאה זה יישלף בשלב 2 (מהר מאוד)
        try:
            new_trans = Translation(original_text=name_lower, translated_text=best_match)
            db.session.add(new_trans)
            db.session.commit()
        except:
            db.session.rollback()
        return best_match

    # 4. מוצא אחרון: גוגל תרגום
    try:
        # אם זה כבר בעברית ואין ב-Cache, פשוט נחזיר את המקור
        if not all(ord(char) < 128 for char in name_lower):
            return name_lower

        translated = translator_to_he.translate(name_lower)
        clean_text = strip_hebrew_diacritics(translated)

        # שמירה ל-DB
        new_trans = Translation(original_text=name_lower, translated_text=clean_text)
        db.session.add(new_trans)
        db.session.commit()

        return clean_text
    except:
        return name_lower

def strip_hebrew_diacritics(text):
    """מסירה ניקוד מהטקסט העברי (כמו שֶׁמֶן -> שמן)"""
    if not text: return ""
    # טווח התווים של הניקוד בעברית ביוניקוד
    regex = re.compile(r'[\u0591-\u05C7]')
    return regex.sub('', text)

def get_english_name(text, is_unit=False):
    """מתרגם לאנגלית ושומר ב-DB. בודק קודם ב-JSON (מצרכים ויחידות)."""
    if not text: return ""
    text_lower = text.lower().strip()

    # א. אם זה כבר אנגלית - החזר כפי שהוא
    if all(ord(char) < 128 for char in text_lower):
        return text_lower

    # ב. אם זו יחידת מידה - בדקי במילון היחידות (UNIT_CONVERSIONS)
    # אנחנו מחפשים את המפתח האנגלי עבור הערך העברי
    if is_unit:
        for eng_key, val in UNIT_CONVERSIONS.items():
            # val הוא רשימה כמו [5, "כפית"] או מחרוזת
            hebrew_val = val[1] if isinstance(val, list) else val
            if hebrew_val == text_lower or eng_key == text_lower:
                return eng_key

    # ג. בדיקה ב-Cache של המצרכים מה-JSON
    if text_lower in reverse_cache:
        return reverse_cache[text_lower]

    # ד. בדיקה ב-DB (האם כבר תרגמנו בעבר)
    stmt = select(Translation).where(Translation.translated_text == text_lower)
    cached = db.session.execute(stmt).scalars().first()

    if cached:
        return cached.original_text

    # ה. תרגום גוגל (מוצא אחרון)
    try:
        translated = translator_to_en.translate(text_lower)
        translated_clean = translated.lower().strip()

        # שמירה ל-DB לצורך מטמון עתידי
        new_entry = Translation(original_text=translated_clean, translated_text=text_lower)
        db.session.add(new_entry)

        return translated_clean
    except Exception as e:
        print(f"--- Translation Error: {e}")
        return text_lower

def auto_stem_hebrew(word):
    """מורידה סיומות עבריות נפוצות (רבים, נקבה) כדי לאפשר השוואה בסיסית בין מילים דומות."""
    if len(word) <= 3: return word
    suffixes = ['ותיהן', 'ותיהם', 'ותינו', 'ותיכם', 'ותיכן', 'יהם', 'יהן', 'ינו', 'יכם', 'יכן', 'ים', 'ות', 'ית', 'ה']
    for suffix in suffixes:
        if word.endswith(suffix):
            return word[:-len(suffix)]
    return word


def normalize_ingredient_name(name):
    """מנקה מילות תיאור (כמו 'קצוץ', 'שטוף') ומחזירה שורש נקי של המרכיב לחיפוש חכם."""
    if not name: return ""
    name = " ".join(name.lower().strip().strip('"').split())
    stop_words = {
        'קצוץ', 'חתוך', 'מגורד', 'גדול', 'קטן', 'בינוני', 'טרי', 'יבש',
        'טחון', 'פרוס', 'שטוף', 'מבושל', 'קר', 'חם', 'מומס', 'של', 'עם', 'ב', 'ל'
    }
    words = name.split()

    clean_stems = [
        auto_stem_hebrew(w)
        for w in words
        if w not in stop_words and len(w) > 1
    ]

    return " ".join(clean_stems)


def normalize_amount(amount, unit):
    """ממירה כמות ויחידה לערך נומרי אחיד לפי ה-JSON המעודכן"""
    if not unit:
        return float(amount), ""

    # ניקוי היחידה כדי שתתאים למפתחות ב-JSON (למשל 'cup' או 'כוס')
    unit_key = str(unit).lower().strip()

    # חיפוש במילון UNIT_CONVERSIONS שנטען מה-JSON
    if unit_key in UNIT_CONVERSIONS:
        conversion_data = UNIT_CONVERSIONS[unit_key]

        # בודק אם זה מבנה של [מכפיל, יחידה] כמו ב-JSON שלך
        if isinstance(conversion_data, list) and len(conversion_data) >= 1:
            factor = conversion_data[0]
            target_unit = conversion_data[1] if len(conversion_data) > 1 else unit_key
            return float(amount) * factor, target_unit

    # אם לא נמצא ב-JSON (כמו במקרה של ה-cup שלך כרגע), מחזיר את המקור
    return float(amount), unit_key