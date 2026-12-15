"""Ajan kayıt sistemi.

Yeni ajan eklemek için:
1) Bu pakete yeni bir modül koy (BaseAgent alt sınıfı),
2) build_agents() listesine ekle.
Arayüz masaları bu listeden otomatik üretir.
"""
from __future__ import annotations

from pathlib import Path

from .base import AgentStatus, BaseAgent
from .editor_agent import EditorAgent
from .planning import PlanningAgent
from .research_agent import ResearchAgent


def build_agents(workspace: Path, live: bool) -> list[BaseAgent]:
    return [
        ResearchAgent(workspace=workspace, live=live),
        PlanningAgent(workspace=workspace, live=live),
        EditorAgent(workspace=workspace, live=live),
    ]


__all__ = ["BaseAgent", "AgentStatus", "build_agents"]
