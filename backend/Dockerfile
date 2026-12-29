FROM python:3.12-slim
ENV HOME=/tmp PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 DB_PATH=/data/db.sqlite3
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && mkdir /data && chown 10001 /data
COPY --chown=10001:10001 . .
RUN DJANGO_SECRET_KEY=build SENSOR_KEY=build python manage.py collectstatic --noinput
USER 10001
CMD ["gunicorn","projet.wsgi","--bind","0.0.0.0:8000","--threads","3","--access-logfile","-"]
