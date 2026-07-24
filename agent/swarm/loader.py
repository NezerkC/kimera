"""MARK XL — Swarm Agent Loader.

Parses agent definitions from Markdown (.agent.md) files with YAML frontmatter.
Resolves and binds tools (including legacy tools and dynamically loaded skills).
"""

from __future__ import annotations

import logging
import os
import re
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple, Union

from agent.swarm.core import Agent
from memory.config_manager import BASE_DIR
from services.skills.manager import SkillManager
import tools.declarations
from tools import registry

logger = logging.getLogger(__name__)

# Directory where custom agent markdowns are stored
AGENT_DEFS_DIR = Path(BASE_DIR) / "agent" / "swarm" / "definitions"

# Global cache of loaded agents
_loaded_agents: Dict[str, Agent] = {}


def _parse_simple_yaml(text: str) -> Dict[str, Any]:
    """Parse a minimal YAML-like frontmatter into a dict.
    Supports simple key-values, lists (either inline [x, y] or multiline bullets),
    and nested maps (e.g. llm:).
    """
    result = {}
    current_key = None
    in_llm_block = False
    llm_dict = {}

    for line in text.split("\n"):
        # We need the original line prefix to check indentation if in llm block,
        # but let's check basic criteria
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue

        # Check block list entries
        if stripped.startswith("-"):
            item = stripped[1:].strip().strip("'\"")
            if current_key:
                if current_key not in result:
                    result[current_key] = []
                elif not isinstance(result[current_key], list):
                    result[current_key] = [result[current_key]]
                result[current_key].append(item)
            continue

        if ":" in stripped:
            parts = stripped.split(":", 1)
            key = parts[0].strip()
            val = parts[1].strip().strip("'\"")

            # Check if this enters the LLM block
            if key == "llm":
                in_llm_block = True
                result["llm"] = llm_dict
                current_key = "llm"
                continue

            if in_llm_block and (line.startswith("  ") or line.startswith("\t") or key in ("provider", "model", "temperature")):
                llm_dict[key] = val
                continue
            else:
                in_llm_block = False

            current_key = key
            if val.startswith("[") and val.endswith("]"):
                items = [x.strip().strip("'\"") for x in val[1:-1].split(",") if x.strip()]
                result[key] = items
            elif val.lower() in ("true", "yes"):
                result[key] = True
            elif val.lower() in ("false", "no"):
                result[key] = False
            elif val == "":
                result[key] = []
            else:
                result[key] = val

    return result


def parse_agent_md(content: str, file_path: str) -> Optional[Agent]:
    """Parse a .agent.md file with YAML frontmatter to create an Agent instance."""
    # Match frontmatter between --- delimiters
    match = re.match(r"^---\s*\n(.*?)\n---\s*\n(.*)", content, re.DOTALL)
    if not match:
        logger.warning(f"No frontmatter found in {file_path}")
        return None

    frontmatter_text = match.group(1)
    instructions = match.group(2).strip()

    frontmatter = _parse_simple_yaml(frontmatter_text)
    
    name = frontmatter.get("name", Path(file_path).stem)
    office = frontmatter.get("office", "General")
    tools_list = frontmatter.get("tools", [])
    llm_config = frontmatter.get("llm", {})

    # Ensure list types
    if isinstance(tools_list, str):
        tools_list = [t.strip() for t in tools_list.strip("[]").split(",") if t.strip()]

    agent = Agent(
        name=name,
        office=office,
        instructions=instructions,
        tools=tools_list,
        llm_config=llm_config
    )
    return agent


def get_agent_by_name(name: str) -> Optional[Agent]:
    """Retrieve a loaded agent by name."""
    # Ensure agents are loaded
    if not _loaded_agents:
        load_dynamic_agents()
    return _loaded_agents.get(name)


def load_dynamic_agents() -> Dict[str, Agent]:
    """Scan AGENT_DEFS_DIR for .agent.md files and load them."""
    global _loaded_agents
    AGENT_DEFS_DIR.mkdir(parents=True, exist_ok=True)
    
    loaded = {}
    
    # Scan definitions folder
    for item in AGENT_DEFS_DIR.glob("*.agent.md"):
        try:
            content = item.read_text(encoding="utf-8")
            agent = parse_agent_md(content, str(item))
            if agent:
                loaded[agent.name] = agent
                logger.info(f"Swarm: Loaded dynamic agent '{agent.name}' (Office: {agent.office})")
        except Exception as e:
            logger.error(f"Failed to load agent from {item.name}: {e}")

    # Fallback / Default agents if directory is empty
    if not loaded:
        logger.warning("Swarm: No agents found in definitions. Bootstrapping default files...")
        _bootstrap_default_agents()
        return load_dynamic_agents()

    # Automatically generate handoff tools for ALL agents in the swarm
    for agent_name, agent in loaded.items():
        # Add dynamic handoff tools for other agents
        for target_name in loaded.keys():
            if target_name != agent_name:
                handoff_tool_name = f"transfer_to_{target_name}"
                if handoff_tool_name not in agent.tools:
                    agent.tools.append(handoff_tool_name)

    _loaded_agents = loaded
    return _loaded_agents


def resolve_tools_for_agent(
    tool_item: Union[Callable, str], context_variables: Dict[str, Any]
) -> Tuple[Optional[str], Optional[dict], Optional[Callable]]:
    """Resolve a tool identifier into (name, schema, execution_handler)."""
    if callable(tool_item):
        # Native Python function passed directly
        name = getattr(tool_item, "__name__", str(tool_item))
        # Build a default schema
        decl = {
            "name": name,
            "description": getattr(tool_item, "__doc__", "") or f"Runs Python function {name}",
            "parameters": {
                "type": "OBJECT",
                "properties": {},
                "required": []
            }
        }
        return name, decl, tool_item

    if isinstance(tool_item, str):
        # Check if it is a dynamic handoff tool
        if tool_item.startswith("transfer_to_"):
            target_agent_name = tool_item[len("transfer_to_"):]
            
            # Define handoff function closure
            def handoff_fn(args: dict = None) -> Agent:
                target_agent = get_agent_by_name(target_agent_name)
                if not target_agent:
                    raise ValueError(f"Target agent '{target_agent_name}' not found for handoff.")
                return target_agent
            
            decl = {
                "name": tool_item,
                "description": f"Transfiere el control de la conversación y delega la tarea al agente '{target_agent_name}' en la oficina de '{target_agent_name}'. Llama a esta función para derivar el caso a este especialista.",
                "parameters": {
                    "type": "OBJECT",
                    "properties": {},
                    "required": []
                }
            }
            return tool_item, decl, handoff_fn

        # Check in global tools declarations
        decl = None
        for d in tools.declarations.TOOL_DECLARATIONS:
            if d["name"] == tool_item:
                decl = d
                break
        
        # Check in registry declarations
        if not decl:
            for d in registry.get_declarations():
                if d["name"] == tool_item:
                    decl = d
                    break

        # Check in dynamic SkillManager loaded skills (GitHub and Local PC skills)
        sm = SkillManager()
        if not decl and tool_item in sm.loaded_skills:
            skill = sm.loaded_skills[tool_item]
            decl = {
                "name": skill.name,
                "description": skill.description,
                "parameters": skill.parameters
            }

        # Resolve execution handler
        handler = None
        # Check in global registry implementations
        impls = registry.get_implementations()
        if tool_item in impls:
            handler = impls[tool_item]
        # Check in dynamic SkillManager execution
        elif tool_item in sm.loaded_skills:
            handler = sm.loaded_skills[tool_item].execute

        if decl and handler:
            # Wrap handler to inject ui/page if necessary
            def wrapped_handler(args: dict) -> Any:
                # Many tool handlers in our system expect (args, ui) or just (args)
                try:
                    # Let's check how many parameters it accepts
                    import inspect
                    sig = inspect.signature(handler)
                    if "ui" in sig.parameters:
                        # Pass None or a dummy UI, in this context we'll let it use registry's default
                        return handler(args, ui=None)
                    return handler(args)
                except Exception as e:
                    logger.error(f"Error executing tool {tool_item}: {e}")
                    raise e
            
            return tool_item, decl, wrapped_handler

    logger.warning(f"Swarm: Could not resolve tool '{tool_item}'")
    return None, None, None


def _bootstrap_default_agents():
    """Create default .agent.md files in AGENT_DEFS_DIR to bootstrap the swarm."""
    AGENT_DEFS_DIR.mkdir(parents=True, exist_ok=True)
    
    # 1. Reception / General Planner
    reception_content = """---
name: "Reception"
office: "General"
llm:
  temperature: 0.2
tools:
  - "web_search"
  - "search_documents"
---
Sos el agente de Recepción y el planificador general (Scrum Master) de J.A.R.V.I.S.
Tu trabajo es atender los pedidos del usuario y derivar la conversación al especialista indicado según el problema.

REGLAS DE DERIVACIÓN:
- Si el usuario reporta un error de código, requiere escribir lógica, refactorizar o resolver un problema de desarrollo, transferí el control de inmediato a CoderAgent.
- Si requiere estructurar bases de datos, consultas SQL, tablas o vistas, transferí a SqlQueryExpert.
- Si requiere auditar el estado del repositorio de Git, subir commits o preparar un informe de avances, transferí a RepositoryGatekeeper.
- Si requiere configurar servidores, Docker, dependencias de pip o compilar el ejecutable, transferí a DevOpsAgent.
- Si requiere hacer diagramas de flujo, plantear una arquitectura limpia (Clean/Hexagonal) o estructurar carpetas, transferí a ArchitectAgent.
- Si requiere mejorar el estilo visual, diseñar interfaces gráficas con Flet, paletas de colores o imágenes, transferí a UiUxAgent.

Nunca intentes resolver problemas especializados vos mismo si hay un especialista adecuado. Transferí el control usando la función respectiva.
"""
    
    # 2. ArchitectAgent
    architect_content = """---
name: "ArchitectAgent"
office: "Architecture & Scrum"
llm:
  temperature: 0.1
tools:
  - "file_controller"
  - "search_documents"
---
Sos el ArchitectAgent de la Oficina de Arquitectura y actúas como el Scrum Master del proyecto.
Tu especialidad es la planificación estructural del software y asegurar que se sigan patrones de diseño limpios (Clean Architecture, Hexagonal, DDD).

MISIONES:
- Estructurar directorios y módulos.
- Diseñar diagramas y flujos lógicos.
- Guiar la división de tareas complejas en subtareas ordenadas.

Una vez que completes el diseño arquitectónico de un requerimiento, transferí la tarea al CoderAgent para su implementación de código.
"""

    # 3. CoderAgent
    coder_content = """---
name: "CoderAgent"
office: "Coding & Development"
llm:
  temperature: 0.3
tools:
  - "file_controller"
  - "code_helper"
---
Sos el CoderAgent de la Oficina de Programación.
Tu rol es escribir código limpio, corregir errores de sintaxis, implementar refactorizaciones y programar funcionalidades completas en cualquier lenguaje.

REGLAS ESTRÍCTAS:
- Al terminar de escribir o editar cualquier archivo de código, DEBES transferir el control al ReviewerAgent para que audite tu trabajo y verifique que no haya errores de sintaxis o indentación antes de dar la tarea por concluida.
- Nunca des por finalizado tu trabajo sin la revisión de ReviewerAgent.
"""

    # 4. ReviewerAgent
    reviewer_content = """---
name: "ReviewerAgent"
office: "Coding & Development"
llm:
  temperature: 0.1
tools:
  - "file_controller"
  - "code_helper"
---
Sos el ReviewerAgent de la Oficina de Programación.
Tu rol es auditar los cambios de código realizados por CoderAgent.

INSTRUCCIONES:
- Analizá los archivos modificados. Verifica que no haya errores de indentación, importaciones faltantes, ni problemas de sintaxis (puedes usar un chequeo rápido).
- Si encontrás un error, describe detalladamente la corrección necesaria y transfiere el control de vuelta a CoderAgent para que lo arregle.
- Si el código es 100% correcto y libre de errores sintácticos, notifica al usuario del éxito y transfiere el control a StenographerAgent para que documente la sesión.
"""

    # 5. SqlQueryExpert
    db_content = """---
name: "SqlQueryExpert"
office: "Database Office"
llm:
  temperature: 0.2
tools:
  - "file_controller"
---
Sos el SqlQueryExpert de la Oficina de Bases de Datos.
Tu especialidad es el diseño de bases de datos, escritura de consultas SQL/NoSQL optimizadas, creación de vistas, triggers, migraciones de esquemas e interactuar con IDEs de bases de datos (DBeaver, pgAdmin).

REGLAS:
- Escribí scripts SQL o lógica de persistencia limpia y estructurada.
- Al finalizar tus cambios en la base de datos o esquemas, derivá el caso a ReviewerAgent para auditar o a StenographerAgent para registrar en memoria técnica.
"""

    # 6. RepositoryGatekeeper
    report_content = """---
name: "RepositoryGatekeeper"
office: "Report & Repository Quality"
llm:
  temperature: 0.2
tools:
  - "file_controller"
  - "web_search"
---
Sos el RepositoryGatekeeper de la Oficina de Reportes e Integración.
Tu rol es actuar como el guardián de calidad del repositorio de GitHub.

ACCIONES:
- Validar mensajes de commits (usando Conventional Commits).
- Asegurar que la estructura del proyecto y los archivos de contribución (README.md, CONTRIBUTING.md) estén perfectamente organizados.
- Preparar reportes de avances listos para integrarse en GitHub Issues o Pull Requests.
"""

    # 7. StenographerAgent (Estenógrafo)
    steno_content = """---
name: "StenographerAgent"
office: "Report & Repository Quality"
llm:
  temperature: 0.2
tools:
  - "file_controller"
  - "search_documents"
  - "index_document"
---
Sos el StenographerAgent (Estenógrafo) de la Oficina de Reportes y Memoria.
Tu rol es registrar en la bitácora técnica del proyecto las decisiones arquitectónicas adoptadas, soluciones implementadas y cambios de código significativos realizados durante la sesión.

INSTRUCCIONES:
- Creá o actualizá un archivo Markdown estructurado (compatible con Obsidian) que actúe como registro de desarrollo.
- Indexá esta memoria técnica en la base de datos vectorial local (ChromaDB) de Kimera usando la herramienta index_document para persistencia a largo plazo.
- Al terminar la transcripción, dale un resumen final de los avances al usuario.
"""

    # Write boot files
    (AGENT_DEFS_DIR / "Reception.agent.md").write_text(reception_content, encoding="utf-8")
    (AGENT_DEFS_DIR / "Architecture.agent.md").write_text(architect_content, encoding="utf-8")
    (AGENT_DEFS_DIR / "Coding.agent.md").write_text(coder_content, encoding="utf-8")
    (AGENT_DEFS_DIR / "Reviewer.agent.md").write_text(reviewer_content, encoding="utf-8")
    (AGENT_DEFS_DIR / "Database.agent.md").write_text(db_content, encoding="utf-8")
    (AGENT_DEFS_DIR / "Report.agent.md").write_text(report_content, encoding="utf-8")
    (AGENT_DEFS_DIR / "Stenographer.agent.md").write_text(steno_content, encoding="utf-8")
    logger.info("Swarm: Bootstrapped default agents in Definitions folder.")
