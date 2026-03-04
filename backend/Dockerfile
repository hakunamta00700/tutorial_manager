FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
  PYTHONDONTWRITEBYTECODE=1 \
  DJANGO_SETTINGS_MODULE=tutorial_manager.settings

WORKDIR /app

RUN pip install --no-cache-dir --upgrade pip uv

COPY pyproject.toml uv.lock README.md /app/
RUN uv sync --no-dev --no-install-project

COPY . /app
RUN chmod +x /app/entrypoint.sh
ENV PATH="/app/.venv/bin:$PATH"

ENTRYPOINT ["/app/entrypoint.sh"]
CMD ["gunicorn", "tutorial_manager.wsgi:application", "--bind", "0.0.0.0:8000"]
