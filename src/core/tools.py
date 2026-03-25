# -*- coding: utf-8 -*-
"""
Financial tools for AI agent.

This module provides a set of tools for interacting with:
  - CoinGecko API (crypto data)
  - Yahoo Finance API (stocks and crypto data)
  - Data analysis and visualization
  - Database storage
"""

import os
import json
import logging
import io
import zipfile
from datetime import datetime
from typing import List, Dict, Any, Optional

import requests
import pandas as pd
import matplotlib.pyplot as plt
import psycopg2
import psycopg2.pool
import yfinance as yf
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from langchain_core.tools import StructuredTool, tool

# === Configuration ===
logger = logging.getLogger(__name__)

COINGECKO_BASE_URL = "https://api.coingecko.com/api/v3"
COINGECKO_VALID_DAYS = [1, 7, 14, 30, 90, 180, 365]

# Database connection pool
_db_pool: Optional[psycopg2.pool.SimpleConnectionPool] = None


# ===========================
# DATABASE UTILITIES
# ===========================

def _initialize_db_pool(db_uri: str) -> None:
    """Initialize the database connection pool."""
    global _db_pool
    if _db_pool is None:
        try:
            _db_pool = psycopg2.pool.SimpleConnectionPool(1, 20, db_uri)
            logger.info("Database connection pool initialized.")
        except Exception as e:
            logger.error(f"Failed to initialize DB pool: {e}")
            raise


def _get_db_connection(db_uri: str) -> Any:
    """Get a connection from the pool."""
    _initialize_db_pool(db_uri)
    return _db_pool.getconn() if _db_pool else None


def _return_db_connection(conn: Any) -> None:
    """Return a connection to the pool."""
    if _db_pool and conn:
        _db_pool.putconn(conn)


# ===========================
# COINGECKO TOOLS
# ===========================

def obtener_info_cripto(coin_id: str) -> str:
    """
    Fetch basic information about a cryptocurrency from CoinGecko.
    
    Args:
        coin_id: CoinGecko coin ID (e.g., 'bitcoin', 'ethereum')
        
    Returns:
        JSON string with name, description, genesis date, and last update
    """
    url = f"{COINGECKO_BASE_URL}/coins/{coin_id}"

    try:
        response = requests.get(url, timeout=10)
        if response.status_code != 200:
            return json.dumps(
                {"error": f"CoinGecko API error for {coin_id}: {response.status_code}"},
                ensure_ascii=False,
                indent=2
            )

        data = response.json()
        
        # Extract and limit description to save LLM tokens
        description_raw = data.get("description", {}).get("en", "")
        description = description_raw.strip() if description_raw else "No description available."
        if len(description) > 500:
            description = description[:500] + "..."

        result = {
            "nombre": data.get("name", "N/A"),
            "descripcion": description,
            "fecha_lanzamiento": data.get("genesis_date", "N/A"),
            "ultima_actualizacion": data.get("last_updated", "N/A")
        }

        return json.dumps(result, ensure_ascii=False, indent=2)

    except requests.exceptions.Timeout:
        return json.dumps(
            {"error": f"Timeout querying CoinGecko for {coin_id}"},
            ensure_ascii=False, indent=2
        )
    except Exception as e:
        logger.error(f"Error fetching crypto info for {coin_id}: {e}")
        return json.dumps(
            {"error": f"Failed to fetch data for {coin_id}: {str(e)}"},
            ensure_ascii=False, indent=2
        )


obtener_info_cripto_tool = StructuredTool.from_function(
    func=obtener_info_cripto,
    name="obtener_info_cripto",
    description="Get name, description, launch date, and last update for a cryptocurrency (CoinGecko ID e.g. 'bitcoin')"
)


def obtener_historico_precios_coingecko(coin_id: str, dias: int) -> str:
    """
    Fetch OHLC daily history from CoinGecko.
    
    Only supports: 1, 7, 14, 30, 90, 180, 365 days.
    
    Args:
        coin_id: CoinGecko coin ID
        dias: Number of days (valid values: 1, 7, 14, 30, 90, 180, 365)
        
    Returns:
        JSON string with OHLC data
    """
    dias_param = dias if dias in COINGECKO_VALID_DAYS else 30

    url = f"{COINGECKO_BASE_URL}/coins/{coin_id}/ohlc"
    params = {"vs_currency": "usd", "days": dias_param}

    try:
        response = requests.get(url, params=params, timeout=10)
        if response.status_code != 200:
            return json.dumps(
                [{"error": f"CoinGecko API error: {response.status_code}"}],
                ensure_ascii=False, indent=2
            )

        data = response.json()
        if not data:
            return json.dumps(
                [{"error": f"No historical data for {coin_id}"}],
                ensure_ascii=False, indent=2
            )

        results = []
        for item in data:
            timestamp_ms, open_p, high_p, low_p, close_p = item
            date_str = datetime.utcfromtimestamp(timestamp_ms / 1000).strftime('%Y-%m-%d')
            results.append({
                "Date": date_str,
                "Open": open_p,
                "High": high_p,
                "Low": low_p,
                "Close": close_p,
                "Volume": None
            })

        return json.dumps(results, ensure_ascii=False, indent=2)

    except Exception as e:
        logger.error(f"Error fetching historical data from CoinGecko: {e}")
        return json.dumps(
            [{"error": f"Failed to fetch historical data: {str(e)}"}],
            ensure_ascii=False, indent=2
        )


obtener_historico_precios_coingecko_tool = StructuredTool.from_function(
    func=obtener_historico_precios_coingecko,
    name="obtener_historico_precios_coingecko",
    description="Get daily OHLC history from CoinGecko for valid periods (1,7,14,30,90,180,365 days)"
)


# ===========================
# YAHOO FINANCE TOOLS
# ===========================

def obtener_info_yahoo(ticker: str) -> str:
    """
    Fetch basic information about an asset from Yahoo Finance.
    
    Args:
        ticker: Asset ticker (e.g., 'BTC-USD', 'AAPL')
        
    Returns:
        JSON string with name, description, first date, and last update
    """
    try:
        asset = yf.Ticker(ticker)
        info = asset.info

        if not isinstance(info, dict) or not info:
            return json.dumps(
                {"error": f"Invalid or non-existent ticker: {ticker}"},
                ensure_ascii=False, indent=2
            )

        name = info.get('shortName', info.get('longName', 'N/A'))
        description_raw = info.get('longBusinessSummary', info.get('description', ''))
        description = description_raw.strip() if description_raw else "No description available."
        if len(description) > 500:
            description = description[:500] + "..."

        history = asset.history(period="max")
        if not history.empty:
            first_date = history.index[0].strftime('%Y-%m-%d')
            last_date = history.index[-1].strftime('%Y-%m-%d')
        else:
            first_date = "N/A"
            last_date = "N/A"

        result = {
            "nombre": name,
            "descripcion": description,
            "fecha_primera_cotizacion": first_date,
            "ultima_actualizacion": last_date
        }

        return json.dumps(result, ensure_ascii=False, indent=2)

    except Exception as e:
        logger.error(f"Error fetching Yahoo info for {ticker}: {e}")
        return json.dumps(
            {"error": f"Failed to fetch data for {ticker}: {str(e)}"},
            ensure_ascii=False, indent=2
        )


obtener_info_yahoo_tool = StructuredTool.from_function(
    func=obtener_info_yahoo,
    name="obtener_info_yahoo",
    description="Get name, description, first date, and last update for an asset (Yahoo Finance ticker e.g. 'BTC-USD', 'AAPL')"
)


def obtener_historico_precios(ticker: str, dias: int) -> str:
    """
    Fetch OHLCV history from Yahoo Finance.
    
    Args:
        ticker: Asset ticker (e.g., 'BTC-USD', 'AAPL')
        dias: Number of recent days to fetch
        
    Returns:
        JSON string with OHLCV data
    """
    try:
        asset = yf.Ticker(ticker)
        df = asset.history(period="max")

        if df.empty:
            return json.dumps(
                {"error": f"No historical data for {ticker}"},
                ensure_ascii=False, indent=2
            )

        df = df.tail(dias).reset_index()

        if 'Date' in df.columns and pd.api.types.is_datetime64_any_dtype(df['Date']):
            df['Date'] = df['Date'].dt.strftime('%Y-%m-%d')

        records = df.to_dict(orient="records")
        return json.dumps(records, ensure_ascii=False, indent=2)

    except Exception as e:
        logger.error(f"Error fetching historical data for {ticker}: {e}")
        return json.dumps(
            {"error": f"Failed to fetch historical data: {str(e)}"},
            ensure_ascii=False, indent=2
        )


obtener_historico_precios_tool = StructuredTool.from_function(
    func=obtener_historico_precios,
    name="obtener_historico_precios",
    description="Get daily OHLCV history from Yahoo Finance for the last N days"
)


# ===========================
# ANALYSIS & VISUALIZATION
# ===========================

@tool
def obtener_y_graficar(ticker: str, dias: int = 30, columna: str = "Close") -> str:
    """
    Fetch price data and generate a chart for the specified column.
    
    Args:
        ticker: Asset ticker (e.g., 'BTC-USD', 'AAPL')
        dias: Number of recent days
        columna: Column to plot ('Open', 'High', 'Low', 'Close', 'Volume')
        
    Returns:
        Path to generated PNG or error message
    """
    try:
        asset = yf.Ticker(ticker)
        df = asset.history(period="max")

        if df.empty:
            return "Error: No historical data available for this ticker."

        df = df.tail(dias).reset_index()

        if columna not in df.columns:
            available = ', '.join(df.columns.tolist())
            return f"Error: Column '{columna}' not found. Available: {available}"

        if 'Date' not in df.columns:
            return "Error: Date column not found."

        df['Date'] = pd.to_datetime(df['Date']).dt.strftime('%Y-%m-%d')

        plt.figure(figsize=(12, 7))
        plt.plot(df['Date'], df[columna], label=columna, color='skyblue', linewidth=2)

        n_ticks = min(len(df['Date']), 10)
        plt.xticks(
            df['Date'].iloc[::max(1, len(df['Date']) // n_ticks)],
            rotation=45, ha='right'
        )

        plt.xlabel("Date", fontsize=12)
        plt.ylabel(f"{columna} (USD)", fontsize=12)
        plt.title(f"{columna} for {ticker} (Last {dias} days)", fontsize=14)
        plt.legend(fontsize=10)
        plt.grid(True, linestyle='--', alpha=0.7)
        plt.tight_layout()

        filename = f"grafico_{ticker}_{columna}.png"
        plt.savefig(filename, dpi=300)
        plt.close()

        return filename

    except Exception as e:
        logger.error(f"Error generating chart: {e}")
        return f"Error generating chart: {str(e)}"


@tool
def calcular_retorno_low_series(precios_low: List[float]) -> str:
    """
    Calculate daily percentage returns from a series of prices.
    
    Args:
        precios_low: List of price values
        
    Returns:
        Formatted string with returns
    """
    try:
        if not precios_low or len(precios_low) < 2:
            return "Error: Need at least 2 prices to calculate returns."

        returns = [0.0]  # First day has no previous return

        for i in range(1, len(precios_low)):
            previous = precios_low[i - 1]
            current = precios_low[i]

            if not isinstance(previous, (int, float)) or not isinstance(current, (int, float)):
                return "Error: Prices must be numeric values."

            if previous == 0:
                returns.append(0.0)
            else:
                ret = (current - previous) / previous * 100
                returns.append(ret)

        # Limit output for LLM context
        if len(returns) > 20:
            formatted = [f"{r:.2f}%" for r in returns[:10]] + ["..."] + [f"{r:.2f}%" for r in returns[-10:]]
            return f"Daily percentage returns (first and last 10): {', '.join(formatted)}"
        else:
            formatted = [f"{r:.2f}%" for r in returns]
            return f"Daily percentage returns: {', '.join(formatted)}"

    except Exception as e:
        logger.error(f"Error calculating returns: {e}")
        return f"Error calculating returns: {str(e)}"


@tool
def guardar_datos_json(datos: List[Dict], nombre_archivo: str = "datos_precios.json") -> str:
    """
    Save a list of data as JSON file.
    
    Args:
        datos: List of dictionaries
        nombre_archivo: Output filename
        
    Returns:
        Confirmation or error message
    """
    try:
        if not isinstance(datos, list) or not all(isinstance(item, dict) for item in datos):
            return "Error: Data must be a list of dictionaries."

        if not nombre_archivo.lower().endswith(".json"):
            nombre_archivo += ".json"

        with open(nombre_archivo, "w", encoding="utf-8") as f:
            json.dump(datos, f, ensure_ascii=False, indent=2)

        return f"Data saved to: {nombre_archivo}"

    except Exception as e:
        logger.error(f"Error saving JSON: {e}")
        return f"Error saving data: {str(e)}"


@tool
def graficar_retorno_series(
    retornos: List[float],
    titulo: str = "Daily Returns"
) -> str:
    """
    Plot a time series of percentage returns.
    
    Args:
        retornos: List of return values
        titulo: Chart title
        
    Returns:
        Path to generated PNG or error message
    """
    try:
        if not retornos or not isinstance(retornos, list):
            return "Error: Invalid or empty returns list."

        returns_numeric = [r for r in retornos if isinstance(r, (int, float))]
        if not returns_numeric:
            return "Error: No valid numeric data in returns list."

        plt.figure(figsize=(12, 7))
        plt.plot(returns_numeric, label="Returns %", color='teal', linewidth=1.5)
        plt.xlabel("Period", fontsize=12)
        plt.ylabel("Return (%)", fontsize=12)
        plt.title(titulo, fontsize=14)
        plt.legend(fontsize=10)
        plt.grid(True, linestyle='--', alpha=0.7)
        plt.axhline(0, color='gray', linestyle='--', linewidth=0.8)
        plt.tight_layout()

        filename = "grafico_retorno.png"
        plt.savefig(filename, dpi=300)
        plt.close()

        return filename

    except Exception as e:
        logger.error(f"Error plotting returns: {e}")
        return f"Error plotting returns: {str(e)}"


# ===========================
# DATABASE TOOLS
# ===========================

@tool
def save_historical_data_to_db(
    ticker: str,
    data: List[Dict[str, Any]]
) -> str:
    """
    Save historical price data to PostgreSQL.
    
    Creates 'historical_prices' table if not exists.
    
    Args:
        ticker: Asset ticker
        data: List of OHLCV data dictionaries
        
    Returns:
        Confirmation or error message
    """
    if not data:
        return "Error: No data to save."

    db_uri = os.getenv("HISTORICAL_DB_URI", os.getenv("DATABASE_URL"))
    if not db_uri:
        return "Error: Database URI not configured in environment."

    conn = None
    try:
        conn = _get_db_connection(db_uri)
        if not conn:
            return "Error: Could not establish database connection."

        cur = conn.cursor()

        # Create table if not exists
        create_table = """
        CREATE TABLE IF NOT EXISTS historical_prices (
            id SERIAL PRIMARY KEY,
            ticker VARCHAR(50) NOT NULL,
            date DATE NOT NULL,
            open NUMERIC(20, 10),
            high NUMERIC(20, 10),
            low NUMERIC(20, 10),
            close NUMERIC(20, 10),
            adj_close NUMERIC(20, 10),
            volume BIGINT,
            source VARCHAR(50),
            UNIQUE (ticker, date)
        );
        """
        cur.execute(create_table)

        # Insert data with upsert logic
        insert_query = """
        INSERT INTO historical_prices 
        (ticker, date, open, high, low, close, adj_close, volume, source)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        ON CONFLICT (ticker, date) DO UPDATE SET
            open = EXCLUDED.open,
            high = EXCLUDED.high,
            low = EXCLUDED.low,
            close = EXCLUDED.close,
            adj_close = EXCLUDED.adj_close,
            volume = EXCLUDED.volume,
            source = EXCLUDED.source;
        """

        records = []
        for row in data:
            if 'Date' in row:
                date_str = row['Date']
                source = 'Yahoo Finance'
            else:
                continue

            records.append((
                ticker,
                date_str,
                row.get('Open'),
                row.get('High'),
                row.get('Low'),
                row.get('Close'),
                row.get('Adj Close'),
                row.get('Volume'),
                source
            ))

        cur.executemany(insert_query, records)
        conn.commit()
        num_rows = cur.rowcount

        logger.info(f"Saved {num_rows} rows for {ticker}")
        return f"Saved {num_rows} historical records for {ticker}"

    except Exception as e:
        if conn:
            conn.rollback()
        logger.error(f"Error saving to database: {e}")
        return f"Error saving data to database: {str(e)}"
    finally:
        if conn:
            _return_db_connection(conn)


# ===========================
# EXPORT & DOWNLOAD FUNCTIONS
# ===========================

def export_data_to_excel(data: List[Dict[str, Any]], ticker: str = "data") -> Optional[bytes]:
    """
    Export financial data to Excel file with professional formatting.
    
    Args:
        data: List of dictionaries with financial data
        ticker: Ticker symbol for filename
        
    Returns:
        bytes: Excel file content
    """
    try:
        if not data:
            logger.warning("No data to export")
            return None
        
        # Create DataFrame
        df = pd.DataFrame(data)
        
        # Create Excel workbook
        wb = Workbook()
        ws = wb.active
        ws.title = "Financial Data"
        
        # Add title
        ws['A1'] = f"Financial Data - {ticker}"
        ws['A1'].font = Font(bold=True, size=14, color="FFFFFF")
        ws['A1'].fill = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid")
        ws.merge_cells('A1:H1')
        ws['A1'].alignment = Alignment(horizontal="center", vertical="center")
        
        # Add metadata
        ws['A2'] = f"Export Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
        ws['A2'].font = Font(italic=True, size=10)
        
        # Add headers (row 4)
        headers = df.columns.tolist()
        for col_idx, header in enumerate(headers, 1):
            cell = ws.cell(row=4, column=col_idx)
            cell.value = header
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
            cell.alignment = Alignment(horizontal="center", vertical="center")
        
        # Add data rows
        for row_idx, row in enumerate(df.values, 5):
            for col_idx, value in enumerate(row, 1):
                cell = ws.cell(row=row_idx, column=col_idx)
                cell.value = value
                cell.alignment = Alignment(horizontal="right")
                
                # Format numbers
                if isinstance(value, (int, float)):
                    if col_idx > 2:  # Data columns (not date/ticker)
                        cell.number_format = '#,##0.00'
        
        # Auto-adjust column widths
        for col_idx, header in enumerate(headers, 1):
            max_length = max(
                len(str(header)),
                max((len(str(row[col_idx-1])) for row in df.values), default=0)
            )
            ws.column_dimensions[chr(64 + col_idx)].width = min(max_length + 2, 50)
        
        # Add borders
        from openpyxl.styles import Border, Side
        thin_border = Border(
            left=Side(style='thin'),
            right=Side(style='thin'),
            top=Side(style='thin'),
            bottom=Side(style='thin')
        )
        
        for row in ws.iter_rows(min_row=4, max_row=ws.max_row, min_col=1, max_col=len(headers)):
            for cell in row:
                cell.border = thin_border
        
        # Save to bytes
        excel_buffer = io.BytesIO()
        wb.save(excel_buffer)
        excel_buffer.seek(0)
        
        logger.info(f"Excel file created for {ticker} with {len(df)} rows")
        return excel_buffer.getvalue()
        
    except Exception as e:
        logger.error(f"Error exporting to Excel: {e}")
        return None


def create_download_package(
    ticker: str,
    data: List[Dict[str, Any]] = None,
    chart_paths: List[str] = None
) -> Optional[bytes]:
    """
    Create a ZIP file with data (Excel) and charts (PNG).
    
    Args:
        ticker: Ticker symbol
        data: Financial data to export
        chart_paths: List of chart file paths to include
        
    Returns:
        bytes: ZIP file content
    """
    try:
        zip_buffer = io.BytesIO()
        
        with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zf:
            # Add Excel file if data provided
            if data:
                excel_content = export_data_to_excel(data, ticker)
                if excel_content:
                    zf.writestr(f"{ticker}_data.xlsx", excel_content)
            
            # Add chart files if provided
            if chart_paths:
                for chart_path in chart_paths:
                    if os.path.exists(chart_path):
                        try:
                            with open(chart_path, 'rb') as f:
                                zf.write(chart_path, arcname=os.path.basename(chart_path))
                            logger.info(f"Added chart to package: {chart_path}")
                        except Exception as e:
                            logger.warning(f"Could not add chart {chart_path}: {e}")
        
        zip_buffer.seek(0)
        logger.info(f"Download package created for {ticker}")
        return zip_buffer.getvalue()
        
    except Exception as e:
        logger.error(f"Error creating download package: {e}")
        return None


# ===========================
# TOOLKIT EXPORT
# ===========================

toolkit = [
    obtener_info_cripto_tool,
    obtener_info_yahoo_tool,
    obtener_historico_precios_coingecko_tool,
    obtener_historico_precios_tool,
    guardar_datos_json,
    save_historical_data_to_db,
    calcular_retorno_low_series,
    obtener_y_graficar,
    graficar_retorno_series
]
