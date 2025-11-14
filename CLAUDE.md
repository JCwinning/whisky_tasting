# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is a whisky tasting AI application built with Python that provides tasting notes using multiple AI agents with RAG (Retrieval-Augmented Generation) capabilities. The app supports both Streamlit and Shiny web interfaces.

## Architecture

### Core Components

- **Multiple AI Agents**: Three specialized whisky expert agents with different personalities and data sources:

  - **DrunkTony (dt)**: Chinese-language agent, uses `drinktony_embed` table
  - **WhiskyFunny (wf)**: English-language agent, uses `whiskyfun_embed` table
  - **WhiskyNotebook (wn)**: English-language agent, uses `whiskynote_embed` table

- **Model Runners** (`run_model_*.py` files): Each agent has its own module that handles:

  - Embedding generation using SiliconFlow API
  - Vector similarity search in DuckDB database
  - LLM conversation with tool calling for RAG
  - Integration with different LLM models (Qwen3-235B, GLM-4.6)
  - Secondary recommendation functionality that returns whisky names and reasons

- **Web Interfaces**:

  - `app.py`: Streamlit-based web interface with dual LLM calls (tasting notes + recommendations)
  - `shiny_app.py`: Shiny-based web interface (alternative UI)

- **Database**: `data/whisky_database.duckdb` containing embedded whisky review data

### Key Files and Structure

- **`run_model_dt.py`**: DrunkTony agent implementation with Chinese LLM models and recommendation system
- **`run_model_wf.py`**: WhiskyFunny agent implementation with English models from whiskyfun.com data
- **`run_model_wn.py`**: WhiskyNotebook agent implementation with English models from whiskynotes.be data
- **`app.py`**: Main Streamlit application with rate limiting, multi-agent support, and recommendation features
- **`shiny_app.py`**: Alternative Shiny-based web interface
- **`rate_limit.json`**: Rate limiting state file (auto-generated)
- **`data/whisky_database.duckdb`**: DuckDB database with 26K+ embedded whisky reviews
- **`www/`**: Static assets directory containing logos and images

### Key Data Flow

1. **Primary LLM Call**: User inputs whisky name → model runner generates embedding → vector similarity search → LLM generates tasting note
2. **Secondary LLM Call**: Extract tasting sections from primary response → recommendation function → LLM generates 2 whisky recommendations with reasons

## Development Commands

### Environment Setup

**Requirements**: Python 3.13+

```bash
# Using UV (recommended)
# Create and activate virtual environment
source .venv/bin/activate

# Install dependencies
uv sync

# Or add dependencies individually
uv add shiny dotenv datetime brand-yml libsass duckdb openai pandas numpy streamlit

# Deactivate when done
deactivate

# Or using pip with requirements.txt
pip install -r requirements.txt
```

### Running Applications

```bash
# Streamlit version (primary)
streamlit run app.py

# Shiny version (alternative)
uv run python -m shiny run --host 0.0.0.0 --port 8000 shiny_app.py
```

### Testing Individual Models

```bash
# Test DrunkTony model
python run_model_dt.py

# Test WhiskyFunny model
python run_model_wf.py

# Test WhiskyNotebook model
python run_model_wn.py
```

### Development Commands

```bash
# Check rate limit status
cat rate_limit.json

# Reset rate limit manually (edit the JSON file)
echo '{"date": "'$(date +%Y-%m-%d)'", "count": 0}' > rate_limit.json

# Validate environment variables
python -c "import os; from dotenv import load_dotenv; load_dotenv(); print('SILICONFLOW_API_KEY:', bool(os.getenv('SILICONFLOW_API_KEY'))); print('MODELSCOPE_API_KEY:', bool(os.getenv('MODELSCOPE_API_KEY')))"

# Test database connection
python -c "import duckdb; conn = duckdb.connect('data/whisky_database.duckdb'); print('Database tables:', conn.execute('SHOW TABLES').fetchall())"

# UV package management commands
uv tree  # Show dependency tree
uv lock  # Update lockfile
uv sync  # Sync dependencies with lockfile

# Python version check
python --version  # Should be 3.13+
```

### Dependency Management

This project uses two dependency management systems:

- **UV** (recommended): Modern Python package manager with `pyproject.toml`
- **pip**: Traditional package manager with `requirements.txt`

The `pyproject.toml` file defines all required dependencies including Streamlit, OpenAI, DuckDB, Pandas, NumPy, and Shiny. Use `uv sync` to install all dependencies from the lockfile for reproducible environments.

## Configuration

### Environment Variables

Required API keys in `.env` file:

- `SILICONFLOW_API_KEY`: For embedding generation via SiliconFlow API
- `MODELSCOPE_API_KEY`: For LLM model access via ModelScope API
- `GEMINI_API_KEY`: Additional model support (optional)


### Rate Limiting

- Configured via `MAX_RUNS_PER_DAY` in `app.py` (default: 80)
- State stored in `rate_limit.json`
- Resets daily based on date

## Database Structure

The DuckDB database contains three main tables:

- `drinktony_embed`: Chinese reviews from drinktony.netlify.app (1.2K reviews)
- `whiskyfun_embed`: English reviews from whiskyfun.com (20K reviews)
- `whiskynote_embed`: English reviews from whiskynotes.be (5K reviews)

Each table stores:

- `full`: Complete review text
- `bottle_embedding`: Vector embeddings for similarity search (BGE-Large-ZH-v1.5 model)

## Agent-Specific Behavior

### DrunkTony (dt)

- **Language**: Chinese
- **Primary Output**: 威士忌名字, 闻香, 品味, 打分 (90-100 scale)
- **Recommendation Output**: 2 whisky names with 原因 (reasons)
- **Model**: Qwen3-235B via ModelScope
- **Embedding Model**: BAAI/bge-large-zh-v1.5 via SiliconFlow
- **Extraction Pattern**: Extracts 闻香 and 品味 sections for recommendations

### WhiskyFunny (wf)

- **Language**: English
- **Primary Output**: Colour, Nose, Mouth, Finish, Comments, SGP score
- **Recommendation Output**: 2 whisky names with Reason
- **Model**: Qwen3-235B via ModelScope
- **Embedding Model**: BAAI/bge-large-zh-v1.5 via SiliconFlow
- **Extraction Pattern**: Extracts Colour, Nose, Mouth, Finish, Comments for recommendations

### WhiskyNotebook (wn)

- **Language**: English
- **Primary Output**: Nose, Mouth, Finish, Score/100
- **Recommendation Output**: 2 whisky names with Reason
- **Model**: GLM-4.6 via ModelScope
- **Embedding Model**: BAAI/bge-large-zh-v1.5 via SiliconFlow
- **Extraction Pattern**: Extracts Nose, Mouth, Finish for recommendations

## Recommendation System Architecture

All three agents implement a two-stage recommendation system:

1. **Tasting Note Generation**: Primary LLM call generates detailed tasting notes
2. **Recommendation Generation**: Secondary LLM call extracts relevant tasting profile sections and generates 2 whisky recommendations with reasons

The recommendation functions (`recommend_whiskies_by_profile`) use different models:

- DrunkTony: DeepSeek-V3.1
- WhiskyFunny: Qwen3-235B-A22B-Instruct-2507
- WhiskyNotebook: GLM-4.5

## Debug Features

Debug logging is available in all recommendation functions to show:

- Extracted tasting sections from primary response
- Content sent to secondary LLM model
- Check console output when testing recommendations

## Common Issues

- API key authentication failures handled with fallback to system keyring
- Empty model responses return graceful error messages in appropriate language
- URL encoding handled for international characters and spaces in web interface
- Rate limiting prevents excessive API calls
- Recommendation parsing handles various response formats from different LLM models