# EMS FastAPI Scaffold

## Run

```bash
python -m venv .venv
. .venv/Scripts/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

## Environment

Copy `.env.example` to `.env` if you need custom settings:

```env
DATABASE_URL=postgresql+psycopg://postgres:postgres@127.0.0.1:5432/ems
AUTO_CREATE_TABLES=true
TOKEN_PREFIX=token_
```

## Notes

- This scaffold now includes SQLAlchemy models and CRUD baseline for `auth/user/project/expense/approval`.
- Password login currently uses plain-text placeholder check; replace with bcrypt before production.
- Authorization expects `Bearer token_<user_id>`.
- Every endpoint returns a standard response envelope:
  - `code`
  - `message`
  - `data`
  - `request_id`
