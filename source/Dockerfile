FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    DATA_DIR=/data \
    DJANGO_SETTINGS_MODULE=garden_project.settings

RUN apt-get update \
    && apt-get install -y --no-install-recommends fonts-dejavu-core \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY manage.py ./
COPY garden_project ./garden_project
COPY garden ./garden
COPY import_example_data.py ./
COPY replace_collection_data.py ./
COPY templates ./templates
COPY static ./static
RUN useradd --create-home --uid 10001 garden \
    && mkdir -p /data \
    && chown -R garden:garden /app /data

USER garden
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/healthz', timeout=3)"
CMD ["sh", "-c", "python manage.py migrate --fake-initial --noinput && exec gunicorn --bind 0.0.0.0:8000 --workers 2 --threads 4 --timeout 120 garden_project.wsgi:application"]
