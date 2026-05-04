import enum
from Recipe_Platform.DAL_Models.Data_Base import db
from Recipe_Platform.Utils.Base_Model import BaseModel

class RecipeCategory(enum.Enum):
    SALADS = "סלטים"; SOUPS = "מרקים"; STARTERS = "מנות ראשונות"
    MAIN_COURSES = "מנות עיקריות"; SIDE_DISHES = "תוספות"; PASTRY = "מאפים ולחמים"
    PIZZA_AND_PASTA = "פיצות ופסטות"; DESSERTS = "קינוחים"; CAKES_AND_COOKIES = "עוגות ועוגיות"
    DRINKS = "משקאות"; SAUCES = "רטבים וממרחים"; BREAKFAST = "ארוחות בוקר"; SNACKS = "נשנושים"

class DishType(enum.Enum):
    PARVE = "פרווה"; DAIRY = "חלבי"; MEAT = "בשרי"; VEGAN = "טבעוני"

class Recipe(BaseModel):
    __tablename__ = 'recipes'

    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True) # אינדקס לשיפור שליפת מתכוני משתמש
    name = db.Column(db.String(100), nullable=False, index=True) # אינדקס לחיפוש שמי מהיר
    description = db.Column(db.Text)
    instructions = db.Column(db.Text)

    # אינדקסים לקטגוריות לשיפור מהירות הסינון בגלריה
    category = db.Column(db.Enum(RecipeCategory), nullable=False, default=RecipeCategory.MAIN_COURSES, index=True)
    dish_type = db.Column(db.Enum(DishType), nullable=False, default=DishType.PARVE, index=True)

    prep_time_minutes = db.Column(db.Integer)
    image_path = db.Column(db.String(255))
    variation_paths = db.Column(db.Text)

    # שדות דירוג משודרגים
    average_rating = db.Column(db.Float, default=0.0)
    rating_count = db.Column(db.Integer, default=0)
    weighted_score = db.Column(db.Float, default=0.0, index=True) # אינדקס למיון "הכי פופולריים"

    ingredients = db.relationship('IngredientEntry', backref='recipe_object', lazy=True, cascade="all, delete-orphan")

    #מחיקה רכה - שמירה בארכיון
    is_deleted = db.Column(db.Boolean, default=False, nullable=False)
    deleted_at = db.Column(db.DateTime, nullable=True)

    # הוספת אילוצים ברמת בסיס הנתונים (Database Constraints)
    __table_args__ = (
        db.CheckConstraint('average_rating >= 0 AND average_rating <= 5', name='check_rating_range'),
        db.CheckConstraint('prep_time_minutes >= 0', name='check_prep_time_positive'),
    )

    def __repr__(self):
        # הצגת אובייקט המתכון בצורה קריאה בדיבאג (משתמש ב-.value של ה-Enum)
        return (f"<Recipe(id={self.id}, user_id={self.user_id}, name='{self.name}', "
                f"category='{self.category.value}', dish_type='{self.dish_type.value}', image_path='{self.image_path}', "
                f"variation_paths='{self.variation_paths}', type='{self.type}', instructions='{self.instructions}')>")