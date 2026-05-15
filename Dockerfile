FROM python:3.13-slim

WORKDIR /app
COPY pyproject.toml README.md ./
COPY src ./src
COPY configs ./configs
COPY migrations ./migrations
COPY plugins ./plugins
RUN pip install --upgrade pip && pip install .

EXPOSE 8080
CMD ["python", "-m", "uvicorn", "mmmeta.api.app:create_app", "--factory", "--host", "0.0.0.0", "--port", "8080"]

