"""Built-in agent registration module.

To add a new agent to the office:
1. Create a subclass of BaseAgent under agents/.
2. Import and append it to DEFAULT_AGENT_CLASSES below.
"""
from __future__ import annotations

from core.base_agent import BaseAgent
from core.llm_client import AsyncLLMClient
from core.registry import AgentRegistry

from .aciklama_agent import AciklamaAgent
from .arastirma_agent import ArastirmaAgent
from .cozumleme_agent import CozumlemeAgent
from .editor_agent import EditorAgent
from .kodlama_agents import BackendKodlamaAgent, FrontendKodlamaAgent
from .planlama_agent import PlanlamaAgent
from .sadelestirme_agent import SadelestirmeAgent
from .test_agent import TestAgent

DEFAULT_AGENT_CLASSES: list[type[BaseAgent]] = [
    PlanlamaAgent,
    ArastirmaAgent,
    CozumlemeAgent,
    BackendKodlamaAgent,
    FrontendKodlamaAgent,
    SadelestirmeAgent,
    TestAgent,
    AciklamaAgent,
    EditorAgent,
]


def register_default_agents(registry: AgentRegistry, llm_client: AsyncLLMClient) -> None:
    """Instantiate and register all default agents into the office registry."""
    for agent_cls in DEFAULT_AGENT_CLASSES:
        registry.register(agent_cls(llm_client))
