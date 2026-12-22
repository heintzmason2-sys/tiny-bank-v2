# Tiny-Bank v2

A personal banking REST API built with Python and Flask.

## Setup

### 1. Clone the repository

```bash
git clone https://github.com/heintzmason2-sys/tiny-bank-v2.git
cd tiny-bank-v2
```

### 2. Create and activate a virtual environment

```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install Flask Flask-SQLAlchemy Flask-Migrate python-dotenv PyJWT
```

### 4. Configure environment variables

Copy `.env.example` to `.env`:

```bash
cp .env.example .env
```

Fill in the values in your `.env` file.

### 5. Run the application

```bash
export FLASK_APP=app
flask run
```

The development server will start locally.

## Environment Variables

Tiny-Bank uses environment variables to keep configuration separate from application code.

| Variable | Description |
|---|---|
| `SECRET_KEY` | Used by Flask for security-related operations, including signing session data. |
| `DATABASE_URL` | Specifies the database connection. The development default is `sqlite:///dev.db`, which creates the database at `instance/dev.db`. |

Copy `.env.example` to `.env` and provide your local values.

The `.env` file should never be committed to GitHub.

## Database Migrations

Tiny-Bank uses Flask-Migrate to manage database schema changes.

### 1. Initialize migrations

Run this once when setting up migrations for the project:

```bash
flask db init
```

### 2. Generate a migration

After making database model changes, generate a migration:

```bash
flask db migrate -m "Describe database changes"
```

### 3. Apply migrations

Apply the generated migration to the database:

```bash
flask db upgrade
```

Migrations allow database schema changes to be tracked and applied without manually rebuilding the database.