from Recipe_Platform.DAL_Models.Data_Base import db
from Recipe_Platform.Utils.Base_Model import BaseModel


class Translation(BaseModel):
    """טבלת מטמון לתרגומים - מחליפה את ה-JSON"""
    __tablename__ = 'translations'

    original_text = db.Column(db.String(100), unique=True, nullable=False, index=True)
    translated_text = db.Column(db.String(100), nullable=False)

    def __repr__(self):
        return f"<Translation {self.original_text} -> {self.translated_text}>"