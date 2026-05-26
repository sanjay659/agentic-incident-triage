import json
import logging

from openai import AzureOpenAI
from opentelemetry import trace
from shared.config import settings
from shared.models import IncidentEvent, TriageDecision

from .base import LLM

logger = logging.getLogger("agent-service.llm.azure_openai")

SYSTEM_PROMPT = """You are an expert SRE incident triage assistant for a production environment.

Your job:
1. Analyze the incident event and all context provided (logs, deployments, runbook).
2. Determine severity, probable cause, and recommended actions.
3. Return ONLY valid JSON matching the exact schema below. No extra text, no markdown.

JSON Schema:
{
  "severity": "low" | "medium" | "high" | "critical",
  "probable_cause": "string - concise root cause analysis",
  "recommended_actions": ["string - specific actionable steps"],
  "confidence": 0.0 to 1.0,
  "requires_approval": true if action is risky else false,
  "notes": "string - any caveats or additional observations"
}

Rules:
- Base severity on: error rate, blast radius, environment, user impact.
- If recent deployment correlates with error spike timing, flag it.
- recommended_actions must be specific and ordered by priority.
- confidence below 0.7 means requires_approval must be true.
- Never hallucinate. Only use provided context.
"""


class AzureOpenAILLM(LLM):
    def __init__(self):
        if not all([settings.AZURE_OPENAI_ENDPOINT, settings.AZURE_OPENAI_API_KEY, settings.AZURE_OPENAI_DEPLOYMENT]):
            raise RuntimeError("Azure OpenAI not configured.")
        self.client = AzureOpenAI(
            azure_endpoint=settings.AZURE_OPENAI_ENDPOINT,
            api_key=settings.AZURE_OPENAI_API_KEY,
            api_version=settings.AZURE_OPENAI_API_VERSION,
        )
        self.deployment = settings.AZURE_OPENAI_DEPLOYMENT
        # Token tracking (shared via metrics collector later)
        self.total_prompt_tokens = 0
        self.total_completion_tokens = 0
        logger.info(f"Azure OpenAI initialized: deployment={self.deployment}")

    async def triage(self, event: IncidentEvent, context: dict) -> TriageDecision:
        tracer = trace.get_tracer("agent-service")

        with tracer.start_as_current_span("llm.azure_openai.chat") as span:
            user_message = json.dumps({
                "incident_event": event.model_dump(),
                "context": context,
            }, indent=2, default=str)

            span.set_attribute("llm.model", self.deployment)
            span.set_attribute("llm.prompt_length", len(user_message))

            try:
                response = self.client.chat.completions.create(
                    model=self.deployment,
                    messages=[
                        {"role": "system", "content": SYSTEM_PROMPT},
                        {"role": "user", "content": user_message},
                    ],
                    temperature=0.2,
                    max_tokens=1000,
                    response_format={"type": "json_object"},
                )

                content = response.choices[0].message.content

                # Track tokens
                usage = response.usage
                if usage:
                    self.total_prompt_tokens += usage.prompt_tokens
                    self.total_completion_tokens += usage.completion_tokens

                    span.set_attribute("llm.prompt_tokens", usage.prompt_tokens)
                    span.set_attribute("llm.completion_tokens", usage.completion_tokens)
                    span.set_attribute("llm.total_tokens", usage.total_tokens)
                    span.set_attribute("llm.total_prompt_tokens_cumulative", self.total_prompt_tokens)
                    span.set_attribute("llm.total_completion_tokens_cumulative", self.total_completion_tokens)

                    logger.info(
                        f"Tokens: prompt={usage.prompt_tokens}, "
                        f"completion={usage.completion_tokens}, "
                        f"total_cumulative={self.total_prompt_tokens + self.total_completion_tokens}"
                    )

                # Parse
                data = json.loads(content)
                decision = TriageDecision(**data)

                span.set_attribute("llm.result.severity", decision.severity)
                span.set_attribute("llm.result.confidence", str(decision.confidence))

                return decision

            except json.JSONDecodeError as e:
                span.set_attribute("llm.error", "invalid_json")
                logger.error(f"LLM returned invalid JSON: {e}")
                content = response.choices[0].message.content
                start = content.find("{")
                end = content.rfind("}")
                if start != -1 and end != -1:
                    data = json.loads(content[start:end+1])
                    return TriageDecision(**data)
                raise

            except Exception as e:
                span.set_attribute("llm.error", str(e))
                logger.error(f"Azure OpenAI call failed: {e}")
                raise