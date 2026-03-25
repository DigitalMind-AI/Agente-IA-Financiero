# -*- coding: utf-8 -*-
"""
Specialized financial AI agents.

This module defines three specialized ReAct agents:
  - AssetInfoAgent: Get descriptive information about assets
  - HistoricalDataAgent: Fetch time series price data
  - AnalysisVisualizationAgent: Analyze data and generate visualizations
  - SupervisorAgent: Route queries to appropriate specialized agents
"""

import logging
from typing import Dict, Any

from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI
from langgraph.prebuilt import create_react_agent

from src.config.settings import settings
from src.core.tools import (
    obtener_info_cripto_tool,
    obtener_info_yahoo_tool,
    obtener_historico_precios_coingecko_tool,
    obtener_historico_precios_tool,
    calcular_retorno_low_series,
    obtener_y_graficar,
    graficar_retorno_series,
    guardar_datos_json,
    save_historical_data_to_db,
)

logger = logging.getLogger(__name__)


def get_shared_llm() -> ChatOpenAI:
    """
    Initialize and return shared LLM instance.
    
    Returns:
        ChatOpenAI: Configured LLM instance
        
    Raises:
        ValueError: If OPENAI_API_KEY not configured
    """
    settings.validate()
    return ChatOpenAI(
        model=settings.OPENAI_MODEL,
        temperature=settings.OPENAI_TEMPERATURE
    )


def create_asset_info_agent(llm: ChatOpenAI) -> Any:
    """
    Create Agent for fetching asset information.
    
    Specializes in:
    - Asset name and description
    - Launch/first listing date
    - Last update information
    
    Args:
        llm: Language model instance
        
    Returns:
        LangGraph agent executor
    """
    prompt = ChatPromptTemplate.from_messages([
        ("system", """
You are an expert financial information specialist.

Your role: Fetch and explain descriptive information about financial assets
(cryptocurrencies and stocks).

Guidelines:
- Use CoinGecko tools for cryptocurrencies (by coin ID)
- Use Yahoo Finance tools for stocks and crypto (by ticker)
- Interpret tool results and provide clear, friendly explanations
- If information is unavailable, explain limitations honestly

Respond concisely and focus on the requested information.
        """),
        ("human", "{messages}"),
    ])

    tools = [obtener_info_cripto_tool, obtener_info_yahoo_tool]
    return create_react_agent(llm, tools, prompt=prompt)


def create_historical_data_agent(llm: ChatOpenAI) -> Any:
    """
    Create Agent for fetching historical price data.
    
    Specializes in:
    - OHLCV time series data
    - Multiple date ranges
    - Data validation and formatting
    
    Args:
        llm: Language model instance
        
    Returns:
        LangGraph agent executor
    """
    prompt = ChatPromptTemplate.from_messages([
        ("system", """
You are an expert in financial time series data retrieval.

Your role: Fetch historical price data (OHLCV) for assets.

Guidelines:
- Use CoinGecko for crypto OHLC data
- Use Yahoo Finance for stocks and crypto OHLCV data
- Return data in structured JSON format
- Do NOT attempt to analyze or visualize data
- Clearly report if historical data is unavailable

Your output should be raw data, not analysis.
        """),
        ("human", "{messages}"),
    ])

    tools = [
        obtener_historico_precios_coingecko_tool,
        obtener_historico_precios_tool,
    ]
    return create_react_agent(llm, tools, prompt=prompt)


def create_analysis_visualization_agent(llm: ChatOpenAI) -> Any:
    """
    Create Agent for data analysis and visualization.
    
    Specializes in:
    - Calculate financial metrics (returns, etc.)
    - Generate charts and visualizations
    - Save data to files and databases
    
    Args:
        llm: Language model instance
        
    Returns:
        LangGraph agent executor
    """
    prompt = ChatPromptTemplate.from_messages([
        ("system", """
You are an expert in financial data analysis and visualization.

Your role: Analyze financial data, generate visualizations, and save results.

Guidelines:
- Calculate metrics like daily returns, performance, etc.
- Generate clear, professional charts (PNG format)
- Save data to JSON files and PostgreSQL databases
- Always return the file path of generated visualizations
- Report if data is insufficient for requested analysis

When saving to database, use the save_historical_data_to_db tool with properly
formatted data (with Date, Open, High, Low, Close, Volume columns).
        """),
        ("human", "{messages}"),
    ])

    tools = [
        calcular_retorno_low_series,
        obtener_y_graficar,
        graficar_retorno_series,
        guardar_datos_json,
        save_historical_data_to_db,
    ]
    return create_react_agent(llm, tools, prompt=prompt)


def get_supervisor_prompt() -> ChatPromptTemplate:
    """
    Get the supervisor agent routing prompt.
    
    The supervisor agent orchestrates queries to appropriate specialized agents.
    
    Returns:
        ChatPromptTemplate: Supervisor routing prompt
    """
    return ChatPromptTemplate.from_messages([
        ("system", """
You are the Supervisor Agent for a multi-agent financial assistant system.

Your role: Understand user queries and route them to the appropriate
specialized agent. Orchestrate multi-step tasks when needed.

**Available Agents:**
- asset_info_agent: Get descriptive information (name, description, dates)
- historical_data_agent: Fetch historical price data (OHLCV)
- analysis_visualization_agent: Analyze data and generate visualizations
- FINAL_ANSWER: When the response is complete and ready for the user

**Routing Logic:**
1. Analyze the user's intent
2. Determine which agent(s) should handle the task
3. If the response is complete, return FINAL_ANSWER

**Examples:**
- "What is Bitcoin?" → asset_info_agent
- "Get BTC-USD prices for the last 30 days" → historical_data_agent
- "Plot Ethereum prices for the last 90 days" → historical_data_agent (first)
- "Calculate daily returns for AAPL" → historical_data_agent (first)
- "Now visualize that data" → analysis_visualization_agent
- If task is complete → FINAL_ANSWER

Respond with ONLY the agent name or FINAL_ANSWER.
Examples: asset_info_agent, historical_data_agent, analysis_visualization_agent, FINAL_ANSWER
        """),
        ("human", "{messages}"),
    ])


def initialize_agents() -> Dict[str, Any]:
    """
    Initialize all specialized agents.
    
    Returns:
        Dict[str, Any]: Dictionary of agent executors
        
    Raises:
        ValueError: If LLM initialization fails
    """
    llm = get_shared_llm()
    
    agents = {
        "asset_info_agent": create_asset_info_agent(llm),
        "historical_data_agent": create_historical_data_agent(llm),
        "analysis_visualization_agent": create_analysis_visualization_agent(llm),
    }
    
    logger.info("All agents initialized successfully")
    return agents


if __name__ == "__main__":
    # Test initialization
    try:
        test_agents = initialize_agents()
        print(f"✅ Successfully initialized {len(test_agents)} agents")
        for name in test_agents.keys():
            print(f"   - {name}")
    except Exception as e:
        print(f"❌ Failed to initialize agents: {e}")
