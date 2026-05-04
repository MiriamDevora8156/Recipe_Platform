from Recipe_Platform.DAL_Models.Data_Base import db
from Recipe_Platform.Utils.Base_Model import BaseModel
from sqlalchemy import UniqueConstraint


# יצירת מודל הדירוג - יורש מ-BaseModel שכולל את ה-id (Primary Key)
class Rating(BaseModel):
    __tablename__ = 'ratings'  # שם הטבלה במסד הנתונים

    # ה-id כבר קיים ב-BaseModel בזכות ההורשה

    # קישור למתכון שמדורג
    recipe_id = db.Column(db.Integer, db.ForeignKey('recipes.id'), nullable=False)

    # קישור למשתמש שביצע את הדירוג
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)

    # הדירוג עצמו (מספר בין 1 ל-5)
    score = db.Column(db.Float, nullable=False)

    # --- שינוי 2: הוספת שדה לתגובה (comment) ---
    # הוספנו שדה טקסט כדי שהשגיאה 'comment' is an invalid keyword לא תחזור
    comment = db.Column(db.Text, nullable=True)
    # אילוץ ייחודיות (Professional Touch):
    # מונע מצב שמשתמש אחד מדרג את אותו המתכון פעמיים בטבלה
    __table_args__ = (UniqueConstraint('user_id', 'recipe_id', name='_user_recipe_rating_uc'),)

    def __repr__(self):
        # ייצוג טקסטואלי של האובייקט (לצורכי Debugging)
        return (f"<Rating(id={self.id}, recipe_id={self.recipe_id}, "
                f"user_id={self.user_id}, score={self.score})>")