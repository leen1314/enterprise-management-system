#!/bin/sh
set -e

echo "Creating database tables..."
python create_tables.py

echo "Bootstrapping admin user..."
python bootstrap.py

echo "Starting server..."
exec uvicorn app.main:app --host 0.0.0.0 --port 8000
