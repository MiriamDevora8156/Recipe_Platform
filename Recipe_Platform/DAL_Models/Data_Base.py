from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import event, Engine # EVENT משמש להאזנה לאירועים במערכת, ו-Engine מייצג את החיבור למסד הנתונים.

# יצירת אובייקט ה-SQLAlchemy
# Flask-SQLAlchemy מנהלת את ה-Session עבורנו בצורה אוטומטית ובטוחה.
db = SQLAlchemy()

# במקום db.engine, אנחנו משתמשים במחלקה הכללית Engine
@event.listens_for(Engine, "connect")
def set_sqlite_pragma(dbapi_connection, connection_record):
    # בדיקה שזה אכן SQLite (כדי לא להריץ פקודות אלו על מסדי נתונים אחרים)
    #מאפשר עבודה עם מסד הנתונים SQLite
    import sqlite3
    if isinstance(dbapi_connection, sqlite3.Connection):
        # cursor - שמאפשר לבצע שאילתות ופקודות על מסד הנתונים
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA journal_mode=WAL")
        cursor.execute("PRAGMA synchronous=NORMAL")
        cursor.close()
