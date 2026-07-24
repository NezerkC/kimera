"""MARK XL — Multi-Agent Swarm Core Engine.

Implements the Swarm loop, dynamic handoffs, and context compression.
Inspired by OpenAI Swarm and Sakana AI Fugu.
"""

from __future__ import annotations

import logging
from typing import Any, Callable, Dict, List, Optional, Union
from providers.base import Message, ToolCall, ToolResult
from agent.llm_helper import ask_llm_sync

logger = logging.getLogger(__name__)


class Agent:
    """Represents a Swarm Agent."""

    def __init__(
        self,
        name: str,
        office: str,
        instructions: Union[str, Callable[[Dict[str, Any]], str]],
        tools: List[Union[Callable, str]] = None,
        llm_config: Optional[Dict[str, Any]] = None,
    ):
        self.name = name
        self.office = office
        self.instructions = instructions
        self.tools = tools or []
        self.llm_config = llm_config or {}

    def get_instructions(self, context_variables: Dict[str, Any]) -> str:
        if callable(self.instructions):
            return self.instructions(context_variables)
        return self.instructions


class Response:
    """Represents the Swarm execution response."""

    def __init__(
        self,
        content: str = "",
        agent: Optional[Agent] = None,
        context_variables: Dict[str, Any] = None,
        messages: List[Dict[str, Any]] = None,
    ):
        self.content = content
        self.agent = agent
        self.context_variables = context_variables or {}
        self.messages = messages or []


class SwarmRunner:
    """Core executor for Swarm agent conversations and handoffs."""

    def __init__(self, ui_callback: Optional[Callable[[str], None]] = None):
        self.ui_callback = ui_callback

    def log(self, text: str):
        logger.info(text)
        if self.ui_callback:
            try:
                self.ui_callback(text)
            except Exception as e:
                logger.error(f"Error in UI callback: {e}")

    def compress_context(
        self, messages: List[Message], agent: Agent, threshold: int = 15
    ) -> List[Message]:
        """Compress old message history to optimize memory usage and token costs.

        Keeps the system instruction, consolidates middle messages into a summary,
        and preserves the last 4 messages intact.
        """
        if len(messages) <= threshold:
            return messages

        self.log(f"🧠 MEMORIA: Optimizando ventana de contexto para '{agent.name}' (Historial largo)...")

        # Keep system prompt, separate recent messages
        system_msgs = [m for m in messages if m.role == "system"]
        non_system = [m for m in messages if m.role != "system"]

        # Preserve the last 4 messages
        preserved_recent = non_system[-4:]
        to_summarize = non_system[:-4]

        # Build summary prompt
        summary_payload = []
        for m in to_summarize:
            content_snippet = m.content[:300] if m.content else ""
            summary_payload.append(f"{m.role.upper()}: {content_snippet}")

        prompt = (
            "Resumí la siguiente conversación de forma concisa. "
            "Extraé las ideas, tareas completadas, código diseñado y decisiones tomadas. "
            "Este resumen se usará como contexto de memoria persistente para el agente.\n\n"
            "Conversación:\n" + "\n".join(summary_payload)
        )

        try:
            summary_text = ask_llm_sync(prompt, "Sos el Agente Estenógrafo. Resumí los hechos técnicos de la sesión.")
            
            # Create a memory consolidation message
            consolidated_message = Message(
                role="system",
                content=f"--- CONSOLIDACIÓN DE MEMORIA DEL PROYECTO (Resumen de pasos anteriores) ---\n{summary_text}\n----------------------------------"
            )

            new_messages = system_msgs + [consolidated_message] + preserved_recent
            self.log("🧠 MEMORIA: Contexto comprimido con éxito.")
            return new_messages
        except Exception as e:
            logger.error(f"Failed to compress context: {e}")
            return messages

    async def run(
        self,
        agent: Agent,
        messages: List[Message],
        context_variables: Dict[str, Any] = None,
        max_turns: int = 10,
    ) -> Response:
        """Run the Swarm agent loop."""
        active_agent = agent
        context_variables = context_variables or {}
        history = list(messages)
        
        # Ensure we have a system prompt with current instructions
        has_system = False
        for i, m in enumerate(history):
            if m.role == "system":
                history[i].content = active_agent.get_instructions(context_variables)
                has_system = True
                break
        
        if not has_system:
            history.insert(0, Message(role="system", content=active_agent.get_instructions(context_variables)))

        active_turn = 0
        last_content = ""

        # Import dynamic resolution utilities
        from agent.swarm.loader import resolve_tools_for_agent
        from providers import create_provider, ProviderConfig
        from memory.config_manager import load_config, get_model

        while active_turn < max_turns:
            active_turn += 1
            
            # Compress context if it gets too long
            history = self.compress_context(history, active_agent)

            # Build tools list for this agent
            agent_tools_declarations = []
            resolved_handlers = {}
            
            # Map tools & handoffs
            for tool_item in active_agent.tools:
                # A tool_item can be a string name or a Callable
                name, decl, handler = resolve_tools_for_agent(tool_item, context_variables)
                if name and decl and handler:
                    agent_tools_declarations.append(decl)
                    resolved_handlers[name] = handler

            self.log(f"🏢 {active_agent.office} ➔ 👤 {active_agent.name} pensando...")

            # Setup customized LLM config or fallback to global config
            cfg = load_config()
            provider_name = active_agent.llm_config.get("provider") or cfg.get("selected_provider", "gemini")
            model_name = active_agent.llm_config.get("model") or get_model(provider_name)
            temp = active_agent.llm_config.get("temperature", 0.3)

            pconfig = ProviderConfig(
                api_key=cfg.get(f"{provider_name}_api_key", ""),
                base_url=cfg.get("ollama_url", "http://localhost:11434") if provider_name == "ollama" else "",
                model=model_name,
                temperature=temp,
                max_tokens=2048,
            )

            try:
                provider = create_provider(provider_name, pconfig)
                
                # Chat with provider
                response_msg = await provider.chat(history, tools=agent_tools_declarations or None)
                
                # Append assistant message to history
                history.append(response_msg)
                
                if response_msg.content:
                    last_content = response_msg.content
                    self.log(f"👤 {active_agent.name}: {response_msg.content}")

                # Handle tool calls
                if response_msg.tool_calls:
                    self.log(f"👤 {active_agent.name} está ejecutando herramientas...")
                    for tc in response_msg.tool_calls:
                        tool_call = ToolCall(id=tc.get("id", ""), name=tc.get("name", ""), args=tc.get("arguments", {}))
                        
                        # Execute
                        if tool_call.name in resolved_handlers:
                            handler = resolved_handlers[tool_call.name]
                            self.log(f"⚙️ Corriendo {tool_call.name} con args: {tool_call.args}")
                            
                            try:
                                # Tool execution
                                result = handler(tool_call.args)
                                
                                # Check if tool call performed a handoff (returned an Agent object)
                                if isinstance(result, Agent):
                                    self.log(f"🔄 DELEGACIÓN: {active_agent.name} transfiere el control a {result.name} (Oficina: {result.office})")
                                    active_agent = result
                                    
                                    # Update system prompt instructions for the new agent
                                    for i, m in enumerate(history):
                                        if m.role == "system":
                                            history[i].content = active_agent.get_instructions(context_variables)
                                            break
                                    
                                    tool_result_str = f"Handoff to agent {active_agent.name} in office {active_agent.office} succeeded."
                                else:
                                    tool_result_str = str(result) if result is not None else "Done."

                            except Exception as e:
                                logger.error(f"Tool {tool_call.name} failed: {e}")
                                tool_result_str = f"Error executing tool: {e}"
                        else:
                            tool_result_str = f"Error: Tool '{tool_call.name}' is not registered."

                        self.log(f"⚙️ Resultado de {tool_call.name}: {tool_result_str[:200]}")
                        
                        # Add tool response to history
                        history.append(Message(
                            role="tool",
                            content=tool_result_str,
                            tool_call_id=tool_call.id,
                            name=tool_call.name
                        ))
                    
                    # Continue runner loop with tool responses/agent handoffs
                    continue
                else:
                    # No tool calls, execution completed for this turn
                    break

            except Exception as e:
                self.log(f"❌ Error en llamada LLM de {active_agent.name}: {e}")
                break

        # Convert Message list to dict format for returning to UI chat loop
        formatted_messages = []
        for m in history:
            formatted_messages.append({
                "role": m.role,
                "content": m.content,
                "tool_calls": m.tool_calls,
                "tool_call_id": m.tool_call_id,
                "name": m.name
            })

        return Response(
            content=last_content,
            agent=active_agent,
            context_variables=context_variables,
            messages=formatted_messages
        )
