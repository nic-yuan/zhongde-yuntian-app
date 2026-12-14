FROM python:3.11-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    ZY_ENV=prod

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app
COPY scripts ./scripts
COPY data ./data
COPY web/dist ./web/dist

EXPOSE 8000

CMD ["python", "scripts/run_all.py", "--host", "0.0.0.0", "--port", "8000"]