"""MARK XL — Swarm Goal Loop.

Manages the autonomous execution loop (Goal Loop) with multi-scale auto-remediation.
"""

from __future__ import annotations

import logging
import subprocess
import sys
from typing import Any, Callable, Dict, List, Optional

from agent.swarm.core import SwarmRunner, Agent, Response
from agent.swarm.loader import get_agent_by_name
from providers.base import Message

logger = logging.getLogger(__name__)


def verify_project_health() -> tuple[bool, str]:
    """Macro scale health check. Runs compilation checks and basic tests if applicable."""
    try:
        # 1. Compile check on changed files or main entry points
        result = subprocess.run(
            [sys.executable, "-m", "py_compile", "main.py"],
            capture_output=True, text=True
        )
        if result.returncode != 0:
            return False, f"Compilación fallida: {result.stderr.strip()}"

        # 2. Run pytest with a fast timeout
        test_result = subprocess.run(
            [sys.executable, "-m", "pytest", "tests/", "-v", "--tb=short"],
            capture_output=True, text=True, timeout=30
        )
        if test_result.returncode != 0:
            # Return stdout/stderr snippet of the failing test
            lines = test_result.stdout.split("\n")
            failing_snippet = "\n".join(lines[-20:])
            return False, f"Pruebas unitarias fallidas:\n{failing_snippet}\n{test_result.stderr}"

        return True, "All tests passed and compilation succeeded."
    except subprocess.TimeoutExpired:
        return False, "Las pruebas unitarias tardaron demasiado y expiraron."
    except Exception as e:
        return False, f"Fallo al ejecutar la verificación de salud: {e}"


async def run_goal(goal: str, ui_callback: Optional[Callable[[str], None]] = None) -> str:
    """Run a goal through the multi-agent swarm with autonomous remediation loops."""
    runner = SwarmRunner(ui_callback=ui_callback)
    
    # 1. Start with the general planner / receptionist agent
    active_agent = get_agent_by_name("Reception")
    if not active_agent:
        return "Error: No se pudo cargar el agente de Recepción."

    runner.log(f"🎯 INICIANDO META GLOBAL: '{goal}'")
    
    # Initial conversation message
    messages = [
        Message(role="user", content=f"Goal: {goal}")
    ]
    
    max_macro_loops = 3
    current_loop = 0
    
    last_response_content = ""
    context_vars = {}

    while current_loop < max_macro_loops:
        current_loop += 1
        runner.log(f"🔄 MACRO BUCLE {current_loop}/{max_macro_loops} (Corriendo Swarm)...")
        
        # Run the Swarm runner
        response = await runner.run(
            agent=active_agent,
            messages=messages,
            context_variables=context_vars,
            max_turns=15
        )
        
        # Save last returned agent and context
        active_agent = response.agent or active_agent
        context_vars = response.context_variables
        last_response_content = response.content
        
        # Update messages history
        # Convert response dict messages back to Message objects
        messages = [
            Message(
                role=m["role"],
                content=m["content"],
                tool_calls=m["tool_calls"],
                tool_call_id=m["tool_call_id"],
                name=m["name"]
            )
            for m in response.messages
        ]

        # 2. Run Macro Scale Verification
        runner.log("🔍 VERIFICACIÓN MACRO: Evaluando el estado del proyecto...")
        success, error_msg = verify_project_health()
        
        if success:
            runner.log("✅ VERIFICACIÓN MACRO: Todo el sistema compila y las pruebas pasaron.")
            break
        else:
            runner.log(f"⚠️ VERIFICACIÓN MACRO FALLIDA: {error_msg[:300]}")
            # Feed the error back to the swarm as a system notification
            # Map handoff back to the architect or coding department to fix the compilation/test errors
            coder_agent = get_agent_by_name("CoderAgent")
            if coder_agent:
                active_agent = coder_agent
                runner.log(f"🔄 REDIRECCIÓN DE ERROR: Derivando al programador '{coder_agent.name}' para solucionar el fallo.")
            
            messages.append(Message(
                role="system",
                content=(
                    f"--- ALERTA DE ERROR DE INTEGRACIÓN (MACRO LOOP) ---\n"
                    f"El sistema ha fallado las pruebas/compilación globales después de tus cambios.\n"
                    f"Detalle del error:\n{error_msg}\n"
                    f"Por favor, revisá el código y aplicá un parche corrector de inmediato."
                )
            ))
            
    # Compile a final transcript
    if current_loop >= max_macro_loops:
        runner.log("⚠️ META FINALIZADA: Se agotó el límite de bucles de auto-corrección.")
    else:
        runner.log("🎉 META LOGRADA: Proyecto funcionando e integrado perfectamente.")

    # Call the Stenographer Agent at the very end to write down the Obsidian log and document
    steno_agent = get_agent_by_name("StenographerAgent")
    if steno_agent:
        runner.log("📊 MEMORIA: Invocando al Estenógrafo para registrar los cambios en la base vectorial...")
        steno_messages = [
            Message(role="system", content=steno_agent.get_instructions(context_vars)),
            Message(role="user", content=f"Documentá el trabajo realizado para la meta: '{goal}'. Resumen final: {last_response_content}")
        ]
        try:
            await runner.run(steno_agent, steno_messages, context_vars, max_turns=3)
        except Exception as e:
            logger.error(f"Failed to run Stenographer Agent: {e}")

    return last_response_content
