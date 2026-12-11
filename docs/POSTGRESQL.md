# Moving from SQLite to PostgreSQL

The app runs on SQLite out of the box (a file in `backend/storage/`). Everything goes through SQLAlchemy, so moving to
PostgreSQL is a configuration change plus one migration command. No route or model code changes.

## Steps

1. Start PostgreSQL (either way):
   ```bash
   docker compose up -d db
   ```
   or install it locally and create a database and user:
   ```sql
   CREATE USER heritage WITH PASSWORD 'heritage';
   CREATE DATABASE heritage OWNER heritage;
   ```
2. In `backend/.env`:
   ```
   DATABASE_URL=postgresql+psycopg://heritage:heritage@localhost:5432/heritage
   AUTO_CREATE_TABLES=false
   ```
   (`psycopg` is already in `requirements.txt`.)
3. Create the tables with Alembic:
   ```bash
   cd backend
   alembic upgrade head
   ```
4. Start the backend. If the database is empty it seeds the sample sites (turn off with `SEED_ON_STARTUP=false`).

## Changing the schema later

```bash
# after editing app/models.py
alembic revision --autogenerate -m "describe the change"
alembic upgrade head
```
Review the generated file in `backend/migrations/versions/` before applying it.

## Notes

* The first migration (`0001_initial_schema.py`) was generated and applied against SQLite in development. Run it once against
  an empty PostgreSQL database before relying on it, and check the result with `\d` in `psql`.
* `AUTO_CREATE_TABLES=true` (default) is for quick local work on SQLite. Do not mix it with Alembic on the same database.
* JSON columns (`top_k`, `timings`, tour `config`) are plain `JSON`. If you later need to query inside them, switch to `JSONB`.
* Uploaded images are **files**, not database rows: the database stores only their paths. Back up `backend/storage/` along
  with the database. `app/storage.py` is the single place to swap for S3/MinIO.
* Moving existing SQLite data: easiest is to re-create the sample data on PostgreSQL (seed) and re-enter real records through
  the admin dashboard. For larger data, use `pgloader`.
