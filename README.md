# 📊 Financial AI Assistant

A multi-agent financial analysis system powered by OpenAI, LangChain, and LangGraph. Get real-time financial data, historical analysis, and AI-powered insights for cryptocurrencies and stocks.

![Version](https://img.shields.io/badge/version-1.0.0-blue)
![Python](https://img.shields.io/badge/python-3.9+-blue)
![License](https://img.shields.io/badge/license-MIT-green)

## 🌟 Features

### 📈 Multi-Agent Architecture
- **Asset Info Agent**: Fetch descriptive information about cryptocurrencies and stocks
- **Historical Data Agent**: Retrieve OHLCV time series data from multiple sources
- **Analysis & Visualization Agent**: Calculate returns, generate charts, and analyze trends
- **Supervisor Agent**: Intelligently route queries to appropriate specialized agents

### 🔗 Data Integration
- **CoinGecko API**: Cryptocurrency data and OHLC history
- **Yahoo Finance**: Stock and crypto data (OHLCV)
- **PostgreSQL**: Persistent data storage for historical prices
- **Streamlit**: Interactive web interface

### 🤖 AI Capabilities
- Conversational interface for financial queries
- Real-time data fetching and analysis
- Automatic chart generation (PNG)
- Multi-step task orchestration
- Conversation memory and context management

## 📋 Prerequisites

- Python 3.9 or higher
- OpenAI API key ([get one here](https://platform.openai.com/api-keys))
- PostgreSQL (optional, for persistent storage)
- pip or conda for package management

## 🚀 Installation

### 1. Clone the Repository

```bash
git clone https://github.com/yourusername/financial-ai-assistant.git
cd financial-ai-assistant
```

### 2. Create Virtual Environment

```bash
# Using venv
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Or using conda
conda create -n financial-ai python=3.9
conda activate financial-ai
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment

Copy `.env.example` to `.env` and fill in your configuration:

```bash
cp .env.example .env
```

Edit `.env` with your values:

```env
# Required
OPENAI_API_KEY=sk-your-api-key-here

# Optional (for database features)
HISTORICAL_DB_URI=postgresql://user:pass@localhost:5432/financial_data
CHECKPOINT_DB_URI=postgresql://user:pass@localhost:5432/checkpoints
```

## 📖 Usage

### Quick Start

```bash
# Run the Streamlit application
streamlit run src/ui/app.py
```

The application will open in your browser at `http://localhost:8501`

### Example Queries

```
# Get asset information
"What is Bitcoin?"
"Tell me about Apple stock"

# Fetch historical data
"Get BTC-USD prices for the last 30 days"
"Show me Ethereum historical data"

# Generate visualizations
"Plot Bitcoin prices for the last 90 days"
"Create a chart of AAPL closing prices"

# Analyze returns
"Calculate daily returns for Bitcoin"
"Show me the historical returns for Tesla stock"

# Complex queries
"Get Ethereum data for 60 days and calculate the returns"
"Analyze Bitcoin and plot the daily returns for the last month"
```

### API Usage (Python)

```python
from src.core.agents import initialize_agents, get_shared_llm
from src.config.settings import settings

# Initialize
llm = get_shared_llm()
agents = initialize_agents()

# Use agents directly
asset_agent = agents["asset_info_agent"]
# ... use agent with LangGraph
```

## 🏗️ Project Structure

```
financial-ai-assistant/
├── .github/
│   └── agents/
│       └── python-ai-engineer.agent.md     # Custom agent definition
├── src/
│   ├── __init__.py
│   ├── ui/
│   │   ├── __init__.py
│   │   └── app.py                          # Streamlit interface
│   ├── core/
│   │   ├── __init__.py
│   │   ├── agents.py                       # Specialized agents
│   │   ├── graph.py                        # LangGraph orchestration
│   │   └── tools.py                        # Financial tools
│   └── config/
│       ├── __init__.py
│       └── settings.py                     # Configuration management
├── assets/
│   └── images/                             # Logos and static images
├── .env.example                            # Environment template
├── .gitignore                              # Git ignore rules
├── requirements.txt                        # Python dependencies
└── README.md                               # This file
```

## 🔧 Configuration

### Environment Variables

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `OPENAI_API_KEY` | ✓ | - | OpenAI API key |
| `OPENAI_MODEL` | - | `gpt-4o-mini` | LLM model to use |
| `OPENAI_TEMPERATURE` | - | `0` | LLM temperature (0-1) |
| `HISTORICAL_DB_URI` | - | - | PostgreSQL for historical data |
| `CHECKPOINT_DB_URI` | - | - | PostgreSQL for experiment tracking |
| `ENVIRONMENT` | - | `development` | `development` or `production` |
| `LOG_LEVEL` | - | `INFO` | Logging level |
| `STREAMLIT_THEME` | - | `dark` | `light` or `dark` |

### Database Setup (Optional)

If using PostgreSQL:

```sql
-- Create database
CREATE DATABASE financial_data;
CREATE DATABASE checkpoints;

-- Grant permissions to your user
GRANT ALL PRIVILEGES ON DATABASE financial_data TO your_user;
GRANT ALL PRIVILEGES ON DATABASE checkpoints TO your_user;
```

## 🧪 Testing

```bash
# Test configuration and imports
python -m pytest tests/ -v

# Test individual agents
python src/core/agents.py
```

## 📦 Dependencies

- **LLM & RAG**: `langchain-core`, `langchain-openai`
- **Orchestration**: `langgraph`
- **Web UI**: `streamlit`
- **Data**: `pandas`, `yfinance`
- **APIs**: `requests`
- **Database**: `psycopg2-binary`, `psycopg`
- **Visualization**: `matplotlib`

See `requirements.txt` for complete list and versions.

## 🔐 Security

### Best Practices

- ✅ **Never** commit `.env` file to version control
- ✅ Use environment variables for all sensitive data
- ✅ Rotate API keys regularly
- ✅ Use strong database passwords
- ✅ Enable HTTPS in production
- ✅ Restrict database access by IP/firewall

### Credentials Management

All API keys and database credentials are loaded from environment variables. Never hardcode secrets in the codebase.

```python
from src.config.settings import settings

# Secure loading of API key
api_key = settings.OPENAI_API_KEY  # From .env
```

## 📈 Future Improvements

- [ ] Real-time data updates with WebSockets
- [ ] Advanced portfolio analysis
- [ ] Risk assessment and metrics
- [ ] Backtesting capabilities
- [ ] Multiple language support
- [ ] API endpoints (FastAPI)
- [ ] Performance caching with Redis
- [ ] Enhanced visualization options
- [ ] Sentiment analysis from news sources
- [ ] Collaborative workspace features

## 🐛 Troubleshooting

### "OpenAI API key not configured"
```bash
# Verify .env file exists and has OPENAI_API_KEY
cat .env | grep OPENAI_API_KEY

# Or set directly
export OPENAI_API_KEY=sk-your-key
```

### "Failed to connect to OpenAI"
- Check your API key is valid
- Verify internet connection
- Check OpenAI API status page
- Review API usage limits in dashboard

### "Database connection failed"
- Verify PostgreSQL is running
- Check connection string in `.env`
- Verify credentials and permissions
- Check firewall rules

### "No module named 'src'"
```bash
# Ensure you're running from project root
cd financial-ai-assistant
export PYTHONPATH="${PWD}"
streamlit run src/ui/app.py
```

## 📚 Documentation

### Agent System

The multi-agent system uses:
- **LangChain**: Tool definition and prompt management
- **LangGraph**: Agent orchestration and state management
- **ReAct Pattern**: Reason + Act for tool use

### Tool Integration

Tools are defined in `src/core/tools.py` with:
- Input validation
- Error handling
- Output formatting
- Logging

### Configuration System

The `src/config/settings.py` module:
- Loads from `.env` file
- Validates required settings
- Provides type-safe access
- Supports environment-specific configs

## 🤝 Contributing

Contributions are welcome! Please:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Make your changes
4. Add tests
5. Submit a pull request

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 👨‍💻 Author: Mateo Soliz - Researcher - Digital Mind. Quito, Ecuador

Created with ❤️ as a financial AI research project.

## 🙏 Acknowledgments

- OpenAI for GPT models and API
- LangChain community for framework and tools
- LangGraph for orchestration capabilities
- Streamlit for rapid UI development
- CoinGecko and Yahoo Finance for data APIs

## 📞 Support

- 📧 Email: mxsoliz@digitalmind-ai.com
- 🐛 Issues: [GitHub Issues](https://github.com/mattx76/financial-ai-assistant/issues)
- 💬 Discussions: [GitHub Discussions](https://github.com/mattx76/financial-ai-assistant/discussions)

---

**Note**: This project is for educational and research purposes. Financial decisions should not be made solely based on AI recommendations. Always conduct your own research and consult with financial professionals.
