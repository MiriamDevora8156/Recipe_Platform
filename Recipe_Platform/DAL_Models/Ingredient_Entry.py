from Recipe_Platform.DAL_Models.Data_Base import db
from Recipe_Platform.Utils.Base_Model import BaseModel

class IngredientEntry(BaseModel):
    __tablename__ = 'ingredients'

    name = db.Column(db.String(100), nullable=False, index=True)
    amount = db.Column(db.Float, nullable=False)
    unit = db.Column(db.String(50))  # כוס, כף, גרם וכו'

    # קשר למתכון אליו הרכיב שייך
    recipe_id = db.Column(db.Integer, db.ForeignKey('recipes.id'), nullable=False)

    def __repr__(self):
        return f"<IngredientEntry(id={self.id}, name='{self.name}', amount={self.amount})>"