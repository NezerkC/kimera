"""MARK XL — Swarm Office Registry.

Groups loaded agents by their respective offices/departments.
Provides a clean lookup interface.
"""

from __future__ import annotations

import logging
from typing import Dict, List
from agent.swarm.core import Agent
from agent.swarm.loader import load_dynamic_agents

logger = logging.getLogger(__name__)


def get_offices_map() -> Dict[str, List[Agent]]:
    """Scan and group all registered agents by their Office."""
    agents = load_dynamic_agents()
    offices = {}
    
    for agent in agents.values():
        office = agent.office
        if office not in offices:
            offices[office] = []
        offices[office].append(agent)
        
    return offices


def get_all_agents() -> Dict[str, Agent]:
    """Retrieve dict of all active agents mapped by name."""
    return load_dynamic_agents()
