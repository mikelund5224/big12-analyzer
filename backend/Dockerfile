FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

RUN mkdir -p /app/data

ENV DB_PATH=/app/data/big12.db

EXPOSE 8000

CMD ["sh", "-c", "python manage.py --season 2025 seed-sample && uvicorn api.main:app --host 0.0.0.0 --port 8000"]
