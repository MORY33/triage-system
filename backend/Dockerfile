FROM python:3.13-slim

WORKDIR /app

RUN pip install poetry

COPY pyproject.toml ./
RUN poetry install --no-root --no-interaction

COPY . .

CMD ["poetry", "run", "uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]
