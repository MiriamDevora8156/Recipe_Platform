# רישום והתחברות
import bcrypt
from flask_jwt_extended import create_access_token
from marshmallow import ValidationError
from Recipe_Platform.DAL_Models.Data_Base import db
from Recipe_Platform.DAL_Models.User import User
from Recipe_Platform.BLL_Services.User_Service.UserSchema import UserRegisterSchema

def register_user(data):
    """ מבצעת רישום משתמש חדש: ולידציה דרך Schema, הצפנת סיסמה, קביעת תפקיד ראשוני (אדמין למשתמש הראשון) ויצירת Token לכניסה."""
    schema = UserRegisterSchema()
    try:
        validated_data = schema.load(data)

        email = validated_data['email'].lower()

        existing_user = db.session.execute(
            db.select(User).filter_by(email=email)
        ).scalar_one_or_none()

        if existing_user:
            return {'success': False, 'message': 'האימייל כבר רשום במערכת.'}

        hashed_pwd = bcrypt.hashpw(validated_data['password'].encode('utf-8'), bcrypt.gensalt())

        # קביעת תפקיד (הראשון אדמין)
        first_user = db.session.execute(db.select(User)).scalar_one_or_none()
        is_first_user = first_user is None
        role = 'ADMIN' if is_first_user else 'READER'

        new_user = User(
            email=email,
            password=hashed_pwd,
            first_name=validated_data['first_name'],
            last_name=validated_data['last_name'],
            date_of_birth=validated_data['date_of_birth'],
            address=validated_data.get('address', ""),
            role=role,
            is_approved_uploader=(role == 'ADMIN')
        )
        new_user.save()  # שימוש ב-BaseModel

        access_token = create_access_token(identity=str(new_user.id))
        return {'success': True, 'access_token': f'Bearer {access_token}', 'user': {'id': new_user.id, 'role': role}}

    except ValidationError as err:
        return {'success': False, 'errors': err.messages}

def login_user(email, password):
    """מבצעת אימות פרטים: בודקת אם המשתמש קיים ואינו בארכיון, משווה סיסמה מגובבת ומחזירה JWT Token.  """
    user = db.session.execute(
        db.select(User).filter_by(email=email)
    ).scalar_one_or_none()

    if not user or user.is_deleted:
        return {'success': False, 'message': 'פרטי התחברות שגויים או משתמש בארכיון.'}

    if not bcrypt.checkpw(password.encode('utf-8'), user.password):
        return {'success': False, 'message': 'סיסמה שגויה.'}

    raw_token = create_access_token(identity=str(user.id))
    return {'success': True, 'access_token': f'Bearer {raw_token}', 'user': {'id': user.id, 'role': user.role}}

def logout_user():
    """ב-JWT, ה-Logout מתבצע בעיקר בצד הלקוח על ידי מחיקת הטוקן. כאן אנחנו רק מחזירים אישור שהפעולה התקבלה. """
    return {
        'success': True,
        'message': 'התנתקות בוצעה. על האפליקציה למחוק את ה-Token מהאחסון המקומי.'
    }