FROM python:3.11-slim

WORKDIR /app

COPY ./pyproject.toml /app/pyproject.toml
COPY ./tools_service /app/tools_service

RUN pip install --no-cache-dir -U pip \
 && pip install --no-cache-dir "uvicorn[standard]" fastapi

EXPOSE 8001
CMD ["uvicorn", "tools_service.main:app", "--host", "0.0.0.0", "--port", "8001"]