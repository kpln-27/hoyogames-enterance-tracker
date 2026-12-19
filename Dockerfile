FROM python:3.13-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /opt/tracker
COPY pyproject.toml ./
COPY app ./app
RUN pip install --no-cache-dir . && useradd --system --uid 10001 tracker && mkdir data && chown tracker data
COPY alembic.ini ./
COPY migrations ./migrations
USER tracker
CMD ["sh", "-c", "alembic upgrade head && exec python -m app.main"]
