<div align="center">

# Recipe Platform

**Backend API** לפלטפורמת שיתוף מתכונים — ניהול משתמשים, מתכונים ודירוגים, בארכיטקטורת שכבות (Layered Architecture).

![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-000000?style=for-the-badge&logo=flask&logoColor=white)
![Flask--RESTX](https://img.shields.io/badge/Flask--RESTX-Swagger-informational?style=for-the-badge&logo=swagger&logoColor=white)
![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy-ORM-D71F00?style=for-the-badge&logo=sqlite&logoColor=white)
![JWT](https://img.shields.io/badge/JWT-Auth-black?style=for-the-badge&logo=jsonwebtokens&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-07405E?style=for-the-badge&logo=sqlite&logoColor=white)

</div>

> ריפו זה מכיל את שכבת השרת (Backend) בלבד. צד הלקוח (Frontend) טרם פותח.

---

## Overview

שרת REST API המספק תשתית מלאה לניהול מתכונים: הרשאות מבוססות תפקידים (Reader / Uploader / Admin), חיפוש מתכונים לפי מצרכים זמינים, דירוגים עם ציון פופולריות משוקלל, ועיבוד תמונות אוטומטי בהעלאה. תיעוד מלא ואינטראקטיבי לכל ה-Endpoints זמין דרך Swagger UI (`/api`).

## Key Features

- אימות JWT והרשאות מדורגות (RBAC): Reader / Uploader / Admin
- CRUD מלא למתכונים, כולל מחיקה רכה וארכוב הפיך
- חיפוש לפי מצרכים זמינים, עם נרמול ותרגום אוטומטי (עברית/אנגלית)
- מערכת דירוגים עם ציון פופולריות משוקלל (Bayesian Average)
- עיבוד תמונות אוטומטי (B&W / Mirror / Sepia) בהעלאת מתכון
- פאנל ניהול: משתמשים, בקשות שדרוג, ארכיון, מבשלים מובילים

## Architecture

```
API_Routes    → Controllers, Swagger models
BLL_Services  → לוגיקה עסקית
DAL_Models    → מודלי ORM (SQLAlchemy)
Utils         → הרשאות, מודל בסיס, שירותי עזר
```

## Getting Started

```bash
git clone <repository-url>
cd Recipe_Platform
python -m venv venv && source venv/bin/activate   # Windows: venv\Scripts\activate

pip install flask flask-sqlalchemy flask-restx flask-jwt-extended flask-migrate bcrypt marshmallow pillow fuzzywuzzy deep-translator

flask db init && flask db migrate -m "Initial migration" && flask db upgrade
python App.py
```

השרת עולה בכתובת `http://127.0.0.1:5000`, ותיעוד ה-API המלא זמין ב-`/api` (Swagger UI).

## Roles

| Role | Permissions |
|---|---|
| Reader | צפייה, דירוג, בקשת שדרוג |
| Uploader | ניהול מתכונים אישיים (טעון אישור מנהל) |
| Admin | שליטה מלאה במערכת |

## Technical Notes

- `SECRET_KEY` ו-`JWT_SECRET_KEY` מוגדרים כרגע בקוד — יש להעביר למשתני סביבה לפני Production.
- בסיס הנתונים: SQLite עם מצב WAL, ניהול סכמה דרך Flask-Migrate.

---

תיעוד API מלא ואינטראקטיבי (כל ה-Endpoints, הפרמטרים והתגובות) זמין ב-Swagger UI לאחר הרצת השרת.
