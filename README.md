[English](README.md) | [中文](_README_CN.md)

# Whisky Tasting AI

A sophisticated AI-powered whisky tasting application that generates detailed tasting notes and whisky recommendations using multiple specialized AI agents with RAG (Retrieval-Augmented Generation) capabilities.


![Screenshot](images/2.png)


![Screenshot](images/3.png)

## Live Demo

### modelscope

https://modelscope.cn/studios/ttflying/whisky_AI_tasting


### shinyapp

 https://jcflyingco.shinyapps.io/ai-whisky-tasting/





## Features

- 🥃 **Multiple AI Agents**: Three specialized whisky experts with different personalities and data sources
- 🔍 **RAG-Powered**: Uses vector similarity search on thousands of real whisky reviews
- 🌐 **Multi-language Support**: Chinese and English language agents
- 🎯 **Specialized Outputs**: Each agent provides unique tasting note formats
- 💻 **Dual Interface**: Both Streamlit and Shiny web interfaces available
- 🛡️ **Rate Limiting**: Built-in usage limits to manage API costs
- 🎯 **AI Recommendations**: Get 2 whisky recommendations with detailed reasons based on tasting profiles

## AI Agents

### DrunkTony (dt)

- **Language**: Chinese
- **Data Source**: 1.2K bottle reviews from [drinktony.netlify.app](https://drinktony.netlify.app)
- **Primary Model**: Qwen3-235B for tasting notes
- **Recommendation Model**: DeepSeek-V3.1 for whisky recommendations
- **Tasting Format**: 威士忌名字, 闻香 (Nose), 品味 (Palate), 打分 (Score) with 90-100 scale
- **Recommendation Format**: 2 whisky names with 原因 (reasons)

### WhiskyFunny (wf)

- **Language**: English
- **Data Source**: 20K bottle reviews from [whiskyfun.com](https://www.whiskyfun.com/)
- **Primary Model**: Qwen3-235B for tasting notes
- **Recommendation Model**: Qwen3-235B-A22B-Instruct-2507 for whisky recommendations
- **Tasting Format**: Colour, Nose, Mouth, Finish, Comments, SGP score
- **Recommendation Format**: 2 whisky names with Reason

### WhiskyNotebook (wn)

- **Language**: English
- **Data Source**: 5K bottle reviews from [whiskynotes.be](https://www.whiskynotes.be/)
- **Primary Model**: GLM-4.6 for tasting notes
- **Recommendation Model**: GLM-4.5 for whisky recommendations
- **Tasting Format**: Nose, Mouth, Finish, Score/100
- **Recommendation Format**: 2 whisky names with Reason

## Installation

### Prerequisites

- Python 3.13+
- UV package manager (recommended) or pip

### Using UV (Recommended)

```bash
# Clone the repository
git clone <your-repo-url>
cd whisky_tasting

# Create and activate virtual environment
source .venv/bin/activate

# Install dependencies (recommended)
uv sync

# Or add dependencies individually
uv add shiny dotenv datetime brand-yml libsass duckdb openai pandas numpy streamlit

# Deactivate when done
deactivate
```

### Using pip

```bash
# Clone the repository
git clone <your-repo-url>
cd whisky_tasting

# Install dependencies
pip install -r requirements.txt
```

## Configuration

1. **Environment Variables**: Create a `.env` file with your API keys:
   
   ```env
   SILICONFLOW_API_KEY=your_siliconflow_api_key
   MODELSCOPE_API_KEY=your_modelscope_api_key
   GEMINI_API_KEY=your_gemini_api_key  # Optional
   ```


### API Keys Required

- **SiliconFlow API**: For embedding generation ([Get API Key](https://siliconflow.cn/))
- **ModelScope API**: For LLM model access ([Get API Key](https://modelscope.cn/))

## Usage

### Running the Streamlit App (Primary Interface)

```bash
streamlit run app.py
```

Open your browser and navigate to `http://localhost:8501`

### Running the Shiny App (Alternative Interface)

```bash
uv run python -m shiny run --host 0.0.0.0 --port 8000 shiny_app.py
```

Open your browser and navigate to `http://localhost:8000`


## Database Structure

The application uses a DuckDB database (`data/whisky_database.duckdb`) containing three tables:

- `drinktony_embed`: Chinese reviews with embeddings
- `whiskyfun_embed`: English reviews from WhiskyFun with embeddings
- `whiskynote_embed`: English reviews from WhiskyNotes with embeddings

Each table stores:

- `full`: Complete review text
- `bottle_embedding`: Vector embeddings for similarity search

## Rate Limiting

- **Daily Limit**: 80 requests per day (configurable via `MAX_RUNS_PER_DAY`)
- **State Storage**: Usage tracked in `rate_limit.json`
- **Reset**: Automatically resets at midnight

## Development

### Project Structure

```
whisky_tasting/
├── app.py                 # Streamlit web interface
├── shiny_app.py          # Shiny web interface
├── run_model_dt.py       # DrunkTony model runner
├── run_model_wf.py       # WhiskyFunny model runner
├── run_model_wn.py       # WhiskyNotebook model runner
├── pyproject.toml        # UV project configuration
├── requirements.txt      # pip requirements
├── rate_limit.json       # Rate limiting state (auto-generated)
├── .env                  # Environment variables (create this)
├── data/                 # Database directory
│   └── whisky_database.duckdb
├── www/                  # Static assets (logos, images)
├── CLAUDE.md            # Development documentation
└── _README_CN.md        # Chinese documentation
```

## Acknowledgments

- **Data Sources**:
  
  - [drinktony.netlify.app](https://drinktony.netlify.app) for Chinese whisky reviews (1.2K reviews)
  - [whiskyfun.com](https://www.whiskyfun.com/) for English whisky reviews (20K reviews)
  - [whiskynotes.be](https://www.whiskynotes.be/) for English whisky reviews (5K reviews)

- **AI Models**:
  
  - **Primary Tasting Models**: [Qwen3-235B](https://modelscope.cn/models?q=Qwen3) and [GLM-4.6](https://modelscope.cn/models/Zhipuai/GLM-4.6) via ModelScope
  - **Recommendation Models**: DeepSeek-V3.1, Qwen3-235B-A22B-Instruct-2507, GLM-4.5
  - **Embedding Model**: [BGE-Large-ZH-v1.5](https://modelscope.cn/models/AI-ModelScope/bge-large-zh-v1.5) via SiliconFlow

- **API Providers**:
  
  - [SiliconFlow](https://siliconflow.cn/) for embedding generation
  - [ModelScope](https://modelscope.cn/) for LLM model access

