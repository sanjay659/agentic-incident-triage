FROM python:3.11-slim

WORKDIR /app

COPY ./pyproject.toml /app/pyproject.toml
COPY ../../libs/shared /app/libs/shared
COPY ./agent_service /app/agent_service

RUN pip install --no-cache-dir -U pip \
 && pip install --no-cache-dir "uvicorn[standard]" fastapi httpx pydantic openai \
 && pip install --no-cache-dir -e /app/libs/shared

EXPOSE 8000
CMD ["uvicorn", "agent_service.main:app", "--host", "0.0.0.0", "--port", "8000"]