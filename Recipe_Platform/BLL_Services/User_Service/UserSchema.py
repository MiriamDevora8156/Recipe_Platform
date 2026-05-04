# ולידציות Marshmallow
from marshmallow import Schema, fields, validate, ValidationError, validates, post_dump
from datetime import date

class UserRegisterSchema(Schema):
    # אימייל: חובה, פורמט תקין, מקסימום 254 תווים
    email = fields.Email(required=True, validate=validate.Length(max=254),
                         error_messages={"required": "חובה להזין אימייל.", "invalid": "כתובת אימייל לא תקינה."})

    # סיסמה: חובה, בדיקת חוזק מקיפה
    password = fields.Str(required=True, validate=[
        validate.Length(min=8, error="הסיסמה חייבת להכיל לפחות 8 תווים."),
        validate.Regexp(
            r"^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[@$!%*?&])",
            error="הסיסמה חייבת לכלול אות גדולה, אות קטנה, מספר ותו מיוחד."
        )
    ])

    # שמות: חובה, 2-30 תווים, אותיות בלבד (עברית/אנגלית)
    first_name = fields.Str(required=True, validate=[
        validate.Length(min=2, max=30, error="שם פרטי חייב להיות בין 2 ל-30 תווים."),
        validate.Regexp(r"^[a-zA-Zא-ת\s]+$", error="שם פרטי חייב להכיל אותיות בלבד.")
    ])
    last_name = fields.Str(required=True, validate=[
        validate.Length(min=2, max=30, error="שם משפחה חייב להיות בין 2 ל-30 תווים."),
        validate.Regexp(r"^[a-zA-Zא-ת\s]+$", error="שם משפחה חייב להכיל אותיות בלבד.")
    ])

    address = fields.Str(required=False, validate=validate.Length(max=200))

    # תאריך לידה: חובה, פורמט YYYY-MM-DD
    date_of_birth = fields.Date(required=True, error_messages={"invalid": "פורמט תאריך לא תקין (YYYY-MM-DD)."})

    @validates("date_of_birth")
    def validate_age(self, value, **kwargs):  # הוספת **kwargs כאן פותרת את השגיאה
        today = date.today()
        # חישוב הגיל
        age = today.year - value.year - ((today.month, today.day) < (value.month, value.day))

        if age < 12:
            raise ValidationError("הרישום מותר מגיל 12 ומעלה בלבד.")
        if age > 120:
            raise ValidationError("תאריך לידה אינו הגיוני.")


class UserLoginSchema(Schema):
    email = fields.Email(required=True)
    password = fields.Str(required=True)