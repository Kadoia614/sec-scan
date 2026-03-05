FROM python:3.11-slim

WORKDIR /app

# Instalar dependências do sistema (incluindo libmagic para python-magic, curl para downloads, jq para parsing JSON)
RUN apt-get update && apt-get install -y --no-install-recommends \
    libmagic1 \
    curl \
    jq \
    build-essential \
    python3-dev \
    && rm -rf /var/lib/apt/lists/*

COPY . .

COPY requirements.txt .
RUN pip install --no-cache-dir wheel uWSGI && \
    pip install --no-cache-dir -r requirements.txt && \
    sed -i 's/DEBUG = True/DEBUG = False/g' ./stratasec/settings.py && \
    sed -i 's/DEBUG=True/DEBUG = False/g' ./stratasec/settings.py && \
    python manage.py makemigrations && \
    python manage.py migrate && \
    python manage.py crontab add && \
    python manage.py crontab add

EXPOSE 8001

CMD ["uwsgi", "--http", "0.0.0.0:8001", "--module", "stratasec.wsgi", "--env", "DJANGO_SETTINGS_MODULE=stratasec.settings", "--reload-mercy=1", "--worker-reload-mercy=1", "--req-logger", "file:/dev/null", "--touch-reload", "./stratasec/settings.py"]