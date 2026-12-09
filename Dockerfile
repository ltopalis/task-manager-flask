FROM python:3.14-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /code

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app
COPY migrations ./migrations

RUN useradd --create-home appuser
USER appuser

EXPOSE 8000
CMD ["sh", "-c", "flask --app app db upgrade && gunicorn --bind 0.0.0.0:${PORT:-8000} 'app:create_app()'"]