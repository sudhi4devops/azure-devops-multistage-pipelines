# Container image for the sample orders-api, built by pipelines/container-pipeline.yml
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY src/ ./src/

ARG APP_VERSION=dev
ENV APP_VERSION=${APP_VERSION}

RUN useradd --uid 10001 --no-create-home appuser
USER 10001

EXPOSE 8000
CMD ["gunicorn", "--bind=0.0.0.0:8000", "--chdir", "src", "app:app"]
