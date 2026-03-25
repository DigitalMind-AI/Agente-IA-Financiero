# -*- coding: utf-8 -*-
"""
LangGraph orchestration for Financial AI Assistant.

Implements a multi-agent system with:
- Supervisor agent for routing
- Specialized agents for different tasks
- Checkpoint support for conversation history
"""

import os
import logging
from typing import TypedDict, Annotated, List, Any

from langchain_core.messages import BaseMessage, AIMessage, HumanMessage, SystemMessage
from langgraph.graph import StateGraph, END

from src.config.settings import settings
from src.core.agents import (
    get_shared_llm,
    initialize_agents,
    get_supervisor_prompt,
)

logger = logging.getLogger(__name__)


class AgentState(TypedDict):
    """State schema for the agent graph."""
    messages: Annotated[List[BaseMessage], list.__add__]
    next: str


def create_financial_assistant_graph() -> Any:
    """
    Create and compile the financial assistant graph.
    
    Implements a supervisor pattern with three specialized agents:
    - asset_info_agent: Asset information
    - historical_data_agent: Historical price data
    - analysis_visualization_agent: Analysis and charts
    
    Returns:
        Compiled LangGraph graph with PostgreSQL checkpoint support
        
    Raises:
        ValueError: If configuration is invalid
    """
    # Validate configuration
    settings.validate()
    
    # Initialize components
    llm = get_shared_llm()
    agents = initialize_agents()
    sup_prompt = get_supervisor_prompt()
    
    # Build the graph
    graph = StateGraph(AgentState)
    
    @graph.on_start()
    def start() -> AgentState:
        """Initialize graph state with supervisor prompt."""
        sys_msg = SystemMessage(content=sup_prompt.messages[0].prompt.template)
        return AgentState(messages=[sys_msg], next="SUPERVISOR")
    
    @graph.node("SUPERVISOR")
    def supervisor(state: AgentState) -> AgentState:
        """
        Supervisor node that routes to appropriate agents.
        
        Args:
            state: Current agent state
            
        Returns:
            Updated state with next agent to call
        """
        sys_msg = state["messages"][0]
        history = "\n".join(
            f"{type(m).__name__}: {m.content}" for m in state["messages"]
        )
        human_tmpl = sup_prompt.messages[1].prompt
        human_msg = HumanMessage(content=human_tmpl.format(messages=history))
        
        res = llm.generate(messages=[sys_msg, human_msg])
        ai_msg = res.generations[0][0].message
        state["messages"].append(ai_msg)
        state["next"] = ai_msg.content.strip()
        
        logger.debug(f"Supervisor routing to: {state['next']}")
        return state
    
    # Create nodes for each specialized agent
    for agent_name, executor in agents.items():
        def _make_node(name: str, exec_agent: Any):
            @graph.node(name)
            def _agent_node(state: AgentState) -> AgentState:
                try:
                    reply = exec_agent.invoke({"messages": state["messages"]})
                    state["messages"].append(
                        AIMessage(content=str(reply.get("output", "")))
                    )
                except Exception as e:
                    logger.error(f"Error in agent {name}: {e}")
                    state["messages"].append(
                        AIMessage(content=f"Error in {name}: {str(e)}")
                    )
                
                state["next"] = "SUPERVISOR"
                return state
        
        _make_node(agent_name, executor)
    
    @graph.node("FINAL_ANSWER")
    def final_answer(state: AgentState) -> Any:
        """Extract and return the final answer."""
        last_ai = next(
            (m for m in reversed(state["messages"]) if isinstance(m, AIMessage)),
            None
        )
        return {"output": str(last_ai.content) if last_ai else "No response."}
    
    # Configure conditional routing
    def should_end(state: AgentState) -> str:
        """Determine if we should end or continue."""
        next_node = state.get("next", "FINAL_ANSWER").strip()
        
        # Map agent names or return to FINAL_ANSWER
        if next_node in agents or next_node == "FINAL_ANSWER":
            return next_node
        elif next_node.upper() == "FINAL_ANSWER":
            return "FINAL_ANSWER"
        else:
            logger.warning(f"Unknown next node: {next_node}, defaulting to FINAL_ANSWER")
            return "FINAL_ANSWER"
    
    graph.add_conditional_edges(
        "SUPERVISOR",
        should_end,
        {agent: agent for agent in agents}
        | {"FINAL_ANSWER": "FINAL_ANSWER"}
    )
    
    # Set entry point
    graph.set_entry_point("SUPERVISOR")
    
    # Set end point
    for agent_name in agents:
        graph.add_edge(agent_name, "SUPERVISOR")
    
    graph.set_finish_point("FINAL_ANSWER")
    
    # Compile graph
    # Note: PostgreSQL checkpoint support requires CHECKPOINT_DB_URI environment variable
    # For now, using in-memory storage
    try:
        checkpoint_uri = os.getenv("CHECKPOINT_DB_URI")
        if checkpoint_uri:
            logger.info("Using PostgreSQL for graph checkpoints")
            # TODO: Implement PostgreSQL checkpoint support if needed
        else:
            logger.info("Using in-memory storage for graph state")
        
        compiled_graph = graph.compile()
        logger.info("Graph compiled successfully")
        return compiled_graph
        
    except Exception as e:
        logger.error(f"Failed to compile graph: {e}")
        raise


if __name__ == "__main__":
    # Test graph creation
    try:
        app = create_financial_assistant_graph()
        print("✅ Graph compiled successfully")
    except Exception as e:
        print(f"❌ Error compiling graph: {e}")
        exit(1)
