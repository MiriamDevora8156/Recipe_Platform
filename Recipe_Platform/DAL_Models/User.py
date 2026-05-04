from Recipe_Platform.DAL_Models.Data_Base import db
from Recipe_Platform.Utils.Base_Model import BaseModel


# יצירת מודל - יורש מ-BaseModel שכולל את ה-id
class User(BaseModel):
    __tablename__ = 'users'  # שם הטבלה במסד הנתונים

    # id כבר קיים ב-BaseModel, לכן אין צורך להגדירו שוב כאן
    password = db.Column(db.String, nullable=False)  # הסיסמה המגובבת
    first_name = db.Column(db.String, nullable=True)  # שם פרטי
    last_name = db.Column(db.String, nullable=True)  # שם משפחה
    date_of_birth = db.Column(db.Date, nullable=True)  # תאריך לידה
    address = db.Column(db.String, nullable=True)  # כתובת
    email = db.Column(db.String, unique=True, nullable=False)  # אימייל ייחודי
    role = db.Column(db.String, default='Reader', nullable=False)  # Admin, Uploader, Reader
    is_approved_uploader = db.Column(db.Boolean, default=False)  # אישור מנהל
    request_role_change = db.Column(db.Boolean, default=False)
    # הגדרת קשר One-to-Many למתכונים - לוגיקה זהה למקור
    recipes = db.relationship("Recipe", backref="uploader", lazy=True, cascade="all, delete-orphan")

    # מחיקה רכה - שמירה בארכיון
    is_deletion_requested = db.Column(db.Boolean, default=False, nullable=True)
    is_deleted = db.Column(db.Boolean, default=False, nullable=False)

    def __repr__(self):
        return (f"<User(id={self.id}, first_name='{self.first_name}', last_name='{self.last_name}', "
                f"email='{self.email}', role='{self.role}', date_of_birth='{self.date_of_birth}', "
                f"address='{self.address}', is_approved_uploader={self.is_approved_uploader})>")