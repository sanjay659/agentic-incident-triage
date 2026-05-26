from abc import ABC, abstractmethod

from shared.models import IncidentEvent, TriageDecision


class LLM(ABC):
    @abstractmethod
    async def triage(self, event: IncidentEvent, context: dict) -> TriageDecision:
        ...