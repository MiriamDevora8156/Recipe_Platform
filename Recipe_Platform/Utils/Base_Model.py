from Recipe_Platform.DAL_Models.Data_Base import db

class BaseModel(db.Model):
    """
    מודל בסיס משודרג - מרכז את כל פעולות ה-ORM במקום אחד.
    מממש את עקרון ה-DRY (Don't Repeat Yourself).
    """
    __abstract__ = True
    id = db.Column(db.Integer, primary_key=True)

    def save(self):
        """שמירה או עדכון של האובייקט במסד הנתונים"""
        try:
            db.session.add(self)
            db.session.commit()
            return self
        except Exception as e:
            db.session.rollback()
            raise e

    def delete(self):
        """מחיקת האובייקט הנוכחי ממסד הנתונים"""
        try:
            db.session.delete(self)
            db.session.commit()
        except Exception as e:
            db.session.rollback()
            raise e

    def update(self, **kwargs):
        """
        עדכון שדות מרובים בצורה דינמית.
        דוגמה לשימוש: user.update(first_name="ישראל", email="new@mail.com")
        """
        for key, value in kwargs.items():
            if hasattr(self, key):
                setattr(self, key, value)
        return self.save()