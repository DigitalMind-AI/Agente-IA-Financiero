# -*- coding: utf-8 -*-
"""
Streamlit UI for Financial AI Assistant.

A conversational interface for querying financial information,
historical data, and generating analysis visualizations.
"""

import os
import sys
import re
import json
import logging
from pathlib import Path
from typing import Any

# Add parent directory to path for imports to work correctly
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

import streamlit as st
from langchain_core.messages import HumanMessage, AIMessage, ToolMessage
from langchain_openai import ChatOpenAI

from langgraph.prebuilt import create_react_agent
from langgraph.checkpoint.memory import MemorySaver
from langchain_core.prompts import ChatPromptTemplate

from src.config.settings import settings
from src.core.tools import toolkit

# === Configuration ===
logger = logging.getLogger(__name__)

# Configure logging
logging.basicConfig(
    level=settings.LOG_LEVEL,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)


# === Streamlit Page Configuration ===
st.set_page_config(
    page_title="📊 Financial AI Assistant",
    layout="wide",
    initial_sidebar_state="expanded"
)


# === Functions ===

def load_config():
    """Load and validate configuration."""
    try:
        settings.validate()
        return True
    except ValueError as e:
        st.error(f"❌ Configuration error: {str(e)}")
        st.stop()


def initialize_llm() -> ChatOpenAI:
    """
    Initialize and test LLM connection.
    
    Returns:
        ChatOpenAI: Configured LLM instance
    """
    try:
        llm = ChatOpenAI(
            model=settings.OPENAI_MODEL,
            temperature=settings.OPENAI_TEMPERATURE
        )
        # Test connection
        _ = llm.invoke([HumanMessage(content="Hello")], timeout=10)
        st.sidebar.success("✅ Connected to OpenAI")
        return llm
    except Exception as e:
        st.sidebar.error("❌ Failed to connect to OpenAI")
        st.sidebar.exception(e)
        st.stop()


def initialize_agent(llm: ChatOpenAI):
    """
    Initialize the ReAct agent with toolkit.
    
    Args:
        llm: Language model instance
        
    Returns:
        Agent executor
    """
    memory = MemorySaver()
    prompt = ChatPromptTemplate.from_messages([
        ("system", """
You are an expert financial analysis assistant.

Your capabilities:
- Fetch asset information (cryptocurrencies and stocks)
- Get historical price data
- Calculate financial metrics
- Generate visualizations and analysis

Use the available tools effectively and provide clear, concise responses.
Explain your findings in a way that's useful for financial decision-making.
        """),
        ("human", "{messages}")
    ])
    
    agent = create_react_agent(llm, toolkit, checkpointer=memory, prompt=prompt)
    return agent


def add_message(role: str, content: str):
    """Add message to chat history."""
    st.session_state.chat_history.append({"role": role, "content": content})


def process_query(query: str, agent: Any):
    """
    Process user query through the agent.
    
    Args:
        query: User question/request
        agent: LangGraph agent executor
        
    Returns:
        Tuple of (response_text, image_paths, tool_outputs)
    """
    add_message("user", query)
    final_text = ""
    images: list[str] = []
    tool_outputs: list[str] = []

    try:
        for step in agent.stream(
            {"messages": [HumanMessage(content=query)]},
            config={"configurable": {"thread_id": "assistant_chat"}}
        ):
            # Capture tool outputs
            for msg in step.get("tools", {}).get("messages", []):
                if isinstance(msg, ToolMessage):
                    text = msg.content.strip()
                    tool_outputs.append(text)
                    
                    # Check if output is an image file
                    if text.lower().endswith(".png") and os.path.exists(text):
                        images.append(text)

            # Capture final agent response
            for msg in reversed(step.get("agent", {}).get("messages", [])):
                if isinstance(msg, AIMessage) and msg.content:
                    final_text = msg.content
                    break

        response = final_text or "⚠️ No response generated"
        add_message("assistant", response)
        return response, images, tool_outputs

    except Exception as e:
        error_msg = f"❌ Error processing query: {str(e)}"
        logger.error(error_msg, exc_info=True)
        add_message("assistant", error_msg)
        return error_msg, [], []


def extract_ticker(query: str) -> str:
    """Extract ticker symbol from query (e.g., 'BTC-USD')."""
    match = re.search(r"\b([A-Za-z0-9]+-[A-Za-z0-9]+)\b", query)
    return match.group(1) if match else ""


# === Session State Initialization ===
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []

if "llm" not in st.session_state:
    load_config()
    st.session_state.llm = initialize_llm()

if "agent" not in st.session_state:
    st.session_state.agent = initialize_agent(st.session_state.llm)


# === UI Components ===

st.title("📊 Financial AI Assistant")

# Sidebar
with st.sidebar:
    st.header("⚙️ Configuration")
    
    # Model info
    st.write(f"**Model:** {settings.OPENAI_MODEL}")
    st.write(f"**Temperature:** {settings.OPENAI_TEMPERATURE}")
    
    # Optional: Load and display logo if available
    logo_path = Path(__file__).parent.parent.parent / "assets" / "images" / "logo.png"
    if logo_path.exists():
        try:
            st.image(str(logo_path), width=150, caption="Financial AI")
        except Exception as e:
            logger.warning(f"Could not load logo: {e}")
    
    st.divider()
    
    # Help section
    st.write("**Quick Tips:**")
    st.write("""
    - Ask for asset info: "What is Bitcoin?"
    - Request data: "Get BTC-USD prices for 30 days"
    - Generate charts: "Plot Ethereum prices"
    - Analyze returns: "Calculate daily returns for AAPL"
    """)


# Main chat interface
st.write("Ask questions about financial assets, get historical data, and generate analysis.")

# Display chat history
for message in st.session_state.chat_history:
    with st.chat_message(message["role"]):
        st.write(message["content"])


# Chat input
if user_query := st.chat_input("What would you like to know about financial assets?"):
    response, image_paths, tool_outputs = process_query(
        user_query,
        st.session_state.agent
    )
    
    # Display assistant response
    with st.chat_message("assistant"):
        st.write(response)
        
        # Display any generated images
        if image_paths:
            st.subheader("📈 Generated Visualizations")
            col1, col2 = st.columns([3, 1])
            
            with col1:
                for img_path in image_paths:
                    try:
                        st.image(img_path, caption=f"Chart: {Path(img_path).name}")
                    except Exception as e:
                        st.warning(f"Could not display image {img_path}: {e}")
            
            # Download buttons for images
            with col2:
                st.write("**📥 Download**")
                for img_path in image_paths:
                    if os.path.exists(img_path):
                        try:
                            with open(img_path, 'rb') as f:
                                st.download_button(
                                    label=f"📊 {Path(img_path).stem}",
                                    data=f.read(),
                                    file_name=Path(img_path).name,
                                    mime="image/png",
                                    use_container_width=True
                                )
                        except Exception as e:
                            st.error(f"Error downloading {img_path}: {e}")
        
        # Extract and export data if available
        if tool_outputs:
            st.subheader("💾 Data Export")
            
            # Try to extract data from tool outputs
            extracted_data = []
            for output in tool_outputs:
                try:
                    if output.strip().startswith('[') and output.strip().endswith(']'):
                        data = json.loads(output)
                        if isinstance(data, list) and len(data) > 0:
                            extracted_data = data
                            break
                except (json.JSONDecodeError, ValueError):
                    pass
            
            if extracted_data:
                # Create download options
                col1, col2, col3 = st.columns(3)
                
                with col1:
                    # Download as Excel
                    try:
                        from src.core.tools import export_data_to_excel
                        excel_content = export_data_to_excel(extracted_data, "financial_data")
                        if excel_content:
                            st.download_button(
                                label="📊 Excel",
                                data=excel_content,
                                file_name="financial_data.xlsx",
                                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                                use_container_width=True
                            )
                    except Exception as e:
                        st.error(f"Error creating Excel: {e}")
                
                with col2:
                    # Download as CSV
                    try:
                        df = pd.DataFrame(extracted_data)
                        csv_content = df.to_csv(index=False)
                        st.download_button(
                            label="📋 CSV",
                            data=csv_content,
                            file_name="financial_data.csv",
                            mime="text/csv",
                            use_container_width=True
                        )
                    except Exception as e:
                        st.error(f"Error creating CSV: {e}")
                
                with col3:
                    # Download as JSON
                    try:
                        json_content = json.dumps(extracted_data, indent=2)
                        st.download_button(
                            label="🔗 JSON",
                            data=json_content,
                            file_name="financial_data.json",
                            mime="application/json",
                            use_container_width=True
                        )
                    except Exception as e:
                        st.error(f"Error creating JSON: {e}")
                
                # Download complete package (ZIP with all)
                if image_paths:
                    st.write("")  # Spacing
                    try:
                        from src.core.tools import create_download_package
                        package_content = create_download_package(
                            "financial_data",
                            extracted_data,
                            image_paths
                        )
                        if package_content:
                            st.download_button(
                                label="📦 Download All (ZIP)",
                                data=package_content,
                                file_name="financial_data_complete.zip",
                                mime="application/zip",
                                use_container_width=True
                            )
                    except Exception as e:
                        st.error(f"Error creating package: {e}")
        
        # Optionally display tool outputs
        if tool_outputs and st.checkbox("Show tool outputs"):
            st.subheader("🔧 Tool Outputs")
            for output in tool_outputs:
                st.code(output, language="json")


# Footer
st.divider()
st.caption("💡 Powered by LangChain, LangGraph, and OpenAI | Built with Streamlit")
