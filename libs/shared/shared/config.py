import os
from pathlib import Path

from dotenv import load_dotenv
from pydantic import BaseModel

# Try multiple paths to find .env
possible_env_paths = [
    Path(os.getcwd()) / ".env",
    Path(os.getcwd()).parent / ".env",
    Path(os.getcwd()).parent.parent / ".env",
    Path(__file__).resolve().parent.parent.parent.parent / ".env",
]

for env_path in possible_env_paths:
    if env_path.exists():
        load_dotenv(env_path)
        print(f"✅ Loaded .env from: {env_path}")
        break
else:
    print("⚠️ No .env file found — using environment variables or defaults")


class Settings(BaseModel):
    ENV: str = os.getenv("ENV", "dev")

    TOOLS_BASE_URL: str = os.getenv("TOOLS_BASE_URL", "http://localhost:8001")
    AGENT_BASE_URL: str = os.getenv("AGENT_BASE_URL", "http://localhost:8000")

    # LLM provider toggle
    LLM_PROVIDER: str = os.getenv("LLM_PROVIDER", "mock")

    # Azure OpenAI
    AZURE_OPENAI_ENDPOINT: str | None = os.getenv("AZURE_OPENAI_ENDPOINT")
    AZURE_OPENAI_API_KEY: str | None = os.getenv("AZURE_OPENAI_API_KEY")
    AZURE_OPENAI_API_VERSION: str = os.getenv("AZURE_OPENAI_API_VERSION", "2024-12-01-preview")
    AZURE_OPENAI_DEPLOYMENT: str | None = os.getenv("AZURE_OPENAI_DEPLOYMENT")

    # Event Hub
    EVENT_HUB_CONNECTION_STRING: str | None = os.getenv("EVENT_HUB_CONNECTION_STRING")
    EVENT_HUB_NAME: str = os.getenv("EVENT_HUB_NAME", "incidents")


settings = Settings()

print(f"🔧 LLM_PROVIDER = {settings.LLM_PROVIDER}")