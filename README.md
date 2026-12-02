# DIORITE — US Startup Profit Intelligence Platform

**Diorite** is a full-stack Artificial Intelligence web application built with **FastAPI**, **Jinja2**, **Pure Custom CSS** (Neo-Brutalist Comic + Glassmorphism aesthetic), **Vanilla JavaScript + Chart.js**, **Scikit-Learn (Multiple Linear Regression)**, and **PostgreSQL**.

---

## 1. Project Structure

```text
diorite/
├── app/
│   ├── __init__.py
│   ├── config.py           # Environment & PostgreSQL / SMTP settings
│   ├── database.py         # SQLAlchemy engine & session management
│   ├── email_service.py    # SMTP + Local Outbox recovery email dispatcher
│   ├── main.py             # FastAPI routes, Auth, CRUD APIs, Admin approval
│   ├── ml_service.py       # Loads joblib pipeline & runs profit inference
│   ├── models.py           # PostgreSQL ORM tables (users, predictions, etc.)
│   ├── schemas.py          # Pydantic request validation schemas
│   └── security.py         # Bcrypt password hashing & session guards
├── data/
│   └── 50_Startups_dataset.csv
├── database/
│   └── diorite_db.sql      # Reference PostgreSQL schema & seed SQL
├── ml/
│   ├── charts/             # High-res EDA & evaluation plots for PDF report
│   ├── diorite_model.joblib
│   ├── model_metadata.json
│   ├── train_model.ipynb   # Jupyter Notebook (EDA, preprocessing, training)
│   └── train_model.py      # Standalone model training script
├── static/
│   ├── css/
│   │   ├── style.css       # Core Neo-Brutalist Comic + Glassmorphism CSS
│   │   └── dashboard.css   # Dashboard, Skeleton Loader & Admin CSS
│   ├── img/
│   │   └── README_LOGO.txt # Drop your custom logo.png here
│   └── js/
│       ├── main.js         # Toast notifications & Landing Page charts
│       └── dashboard.js    # Skeleton loader, CRUD modals, search & charts
├── templates/              # Jinja2 HTML templates (Full English)
├── .env.example
├── record_demo.py          # Automated Playwright + FFmpeg video demo recorder
├── requirements.txt
├── seed.py                 # Auto-creates diorite_db & seeds demo accounts/data
└── README.md
```

---

## 2. Quick Setup Guide (Windows + VS Code + PostgreSQL)

### Step 1: Create & Activate Virtual Environment (`venv`)
Open the `diorite` folder in **VS Code**, open the Terminal (`Ctrl + ~`), and create a virtual environment (Python 3.13 recommended for full binary wheel compatibility):

```powershell
py -3.14 -m venv venv
.env\Scripts\Activate.ps1
pip install -r requirements.txt
```

### Step 2: Configure Environment Variables
Copy `.env.example` to `.env` and adjust `DB_PASSWORD` to match your local PostgreSQL `postgres` password:

```powershell
copy .env.example .env
```

### Step 3: Train Model & Seed PostgreSQL (`diorite_db`)
Ensure your local PostgreSQL service is running on `localhost:5432`, then run:

```powershell
python ml/train_model.py
python seed.py
```

`seed.py` automatically creates the `diorite_db` database (if it does not exist yet), creates all tables, and populates:
- **Demo User:** `user1@diorite.app` / `user123123` (with 8 startup scenarios)
- **Demo Admin:** `HeroZes@diorite.app` / `a+b1x1+b2x2+bnxn`

### Step 4: Add Your Custom Logo (Optional)
Place your transparent logo image at `static/img/logo.png`. Diorite will immediately render it in the navbar, auth cards, and footer.

### Step 5: Run the Application
```powershell
uvicorn app.main:app --reload
```
Open **http://127.0.0.1:8000** in your browser.

---

## 3. Automated Demo Video Recording (`record_demo.py`)

To record a clean `.mp4` demonstration automatically:

```powershell
playwright install chromium
python record_demo.py
```
The script automatically walks through the Landing Page, Contact Us, Login, Dashboard Skeleton Load, Create/Search/Edit/Delete Prediction, CSV Export, Profile Edit, Forgot Password, and Admin Approval + Email Dispatch, saving the final video as `diorite_demo.mp4`.

---

## 4. Exporting PostgreSQL Database to `.sql`

To export both the schema and all records of `diorite_db` for submission:

```powershell
pg_dump -U postgres -h localhost -p 5432 -F p -d diorite_db -f database/diorite_db_export.sql
```
