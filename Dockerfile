FROM python:3.12-slim

WORKDIR /app

COPY backend/requirements.txt ./backend/requirements.txt
RUN pip install --no-cache-dir -r ./backend/requirements.txt

COPY backend/ ./backend/
COPY templates/ ./templates/
COPY static/ ./static/
COPY alembic.ini ./alembic.ini
COPY migrations/ ./migrations

ENV PYTHONPATH=/app/backend

EXPOSE 8080

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8080"]
