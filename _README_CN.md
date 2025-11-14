[English](README.md) | [中文](_README_CN.md)

# 威士忌品鉴AI

一款基于AI驱动的威士忌品鉴应用，使用多个专业AI代理和RAG（检索增强生成）技术生成详细的品鉴笔记和威士忌推荐。

![Screenshot](images/0.png)


![Screenshot](images/1.png)

## 在线演示


### modelscope

https://modelscope.cn/studios/ttflying/whisky_AI_tasting


### shinyapp

 https://jcflyingco.shinyapps.io/ai-whisky-tasting/


## 功能特性

- 🥃 **多AI代理**: 三个具有不同个性和数据源的专业威士忌专家
- 🔍 **RAG驱动**: 基于数千条真实威士忌评论的向量相似性搜索
- 🌐 **多语言支持**: 中文和英文语言代理
- 🎯 **专业输出**: 每个代理提供独特的品鉴笔记格式
- 💻 **双界面**: 同时提供Streamlit和Shiny网页界面
- 🛡️ **使用限制**: 内置使用限制以管理API成本
- 🎯 **AI推荐**: 基于品鉴特征获取2个威士忌推荐及详细原因

## AI代理

### 醉酒东尼 (DrunkTony - dt)

- **语言**: 中文
- **数据源**: 来自 [drinktony.netlify.app](https://drinktony.netlify.app) 的1.2K瓶装威士忌评论
- **主要模型**: Qwen3-235B 用于生成品鉴笔记
- **推荐模型**: DeepSeek-V3.1 用于威士忌推荐
- **品鉴格式**: 威士忌名字, 闻香, 品味, 打分 (90-100分制)
- **推荐格式**: 2个威士忌名称 + 原因

### 威士忌趣谈 (WhiskyFunny - wf)

- **语言**: 英文
- **数据源**: 来自 [whiskyfun.com](https://www.whiskyfun.com/) 的20K瓶装威士忌评论
- **主要模型**: Qwen3-235B 用于生成品鉴笔记
- **推荐模型**: Qwen3-235B-A22B-Instruct-2507 用于威士忌推荐
- **品鉴格式**: Colour, Nose, Mouth, Finish, Comments, SGP评分
- **推荐格式**: 2个威士忌名称 + Reason

### 威士忌笔记 (WhiskyNotebook - wn)

- **语言**: 英文
- **数据源**: 来自 [whiskynotes.be](https://www.whiskynotes.be/) 的5K瓶装威士忌评论
- **主要模型**: GLM-4.6 用于生成品鉴笔记
- **推荐模型**: GLM-4.5 用于威士忌推荐
- **品鉴格式**: Nose, Mouth, Finish, Score/100
- **推荐格式**: 2个威士忌名称 + Reason

## 安装

### 系统要求

- Python 3.13+
- UV包管理器（推荐）或pip

### 使用UV（推荐）

```bash
# 克隆仓库
git clone <your-repo-url>
cd whisky_tasting

# 创建并激活虚拟环境
source .venv/bin/activate

# 安装依赖（推荐）
uv sync

# 或单独添加依赖
uv add shiny dotenv datetime brand-yml libsass duckdb openai pandas numpy streamlit

# 完成后停用
deactivate
```

### 使用pip

```bash
# 克隆仓库
git clone <your-repo-url>
cd whisky_tasting

# 安装依赖
pip install -r requirements.txt
```

## 配置

1. **环境变量**: 创建 `.env` 文件并添加您的API密钥：

   ```env
   SILICONFLOW_API_KEY=your_siliconflow_api_key
   MODELSCOPE_API_KEY=your_modelscope_api_key
   GEMINI_API_KEY=your_gemini_api_key  # 可选
   ```


### 必需的API密钥

- **SiliconFlow API**: 用于嵌入生成 ([获取API密钥](https://siliconflow.cn/))
- **ModelScope API**: 用于大语言模型访问 ([获取API密钥](https://modelscope.cn/))

## 使用方法

### 运行Streamlit应用（主界面）

```bash
streamlit run app.py
```

在浏览器中打开 `http://localhost:8501`

### 运行Shiny应用（备用界面）

```bash
uv run python -m shiny run --host 0.0.0.0 --port 8000 shiny_app.py
```

在浏览器中打开 `http://localhost:8000`


## 数据库结构

应用使用DuckDB数据库（`data/whisky_database.duckdb`），包含三个表：

- `drinktony_embed`: 中文评论及嵌入
- `whiskyfun_embed`: 来自WhiskyFun的英文评论及嵌入
- `whiskynote_embed`: 来自WhiskyNotes的英文评论及嵌入

每个表存储：

- `full`: 完整评论文本
- `bottle_embedding`: 用于相似性搜索的向量嵌入

## 使用限制

- **每日限制**: 每天80次请求（可通过 `MAX_RUNS_PER_DAY` 配置）
- **状态存储**: 使用情况在 `rate_limit.json` 中跟踪
- **重置**: 在午夜自动重置

## 开发

### 项目结构

```
whisky_tasting/
├── app.py                 # Streamlit网页界面
├── shiny_app.py          # Shiny网页界面
├── run_model_dt.py       # 醉酒东尼模型运行器
├── run_model_wf.py       # 威士忌趣谈模型运行器
├── run_model_wn.py       # 威士忌笔记模型运行器
├── pyproject.toml        # UV项目配置
├── requirements.txt      # pip依赖
├── rate_limit.json       # 使用限制状态（自动生成）
├── .env                  # 环境变量（需创建）
├── data/                 # 数据库目录
│   └── whisky_database.duckdb
├── www/                  # 静态资源（标志、图片）
├── CLAUDE.md            # 开发文档
└── _README_CN.md        # 中文文档
```

### 架构组件

- **模型运行器**: 处理每个代理的嵌入、搜索和双LLM交互
- **网页界面**: Streamlit和Shiny实现，包含推荐功能
- **数据库层**: DuckDB，跨26K+评论的向量相似性搜索
- **API集成**:
  - SiliconFlow用于嵌入（BGE-Large-ZH-v1.5模型）
  - ModelScope用于主要LLM（Qwen3-235B, GLM-4.6）
  - 多种推荐模型（DeepSeek-V3.1, Qwen3-235B, GLM-4.5）
- **推荐引擎**: 提取品鉴特征并生成个性化威士忌建议


## 致谢

- **数据源**:

  - [drinktony.netlify.app](https://drinktony.netlify.app) 中文威士忌评论（1.2K评论）
  - [whiskyfun.com](https://www.whiskyfun.com/) 英文威士忌评论（20K评论）
  - [whiskynotes.be](https://www.whiskynotes.be/) 英文威士忌评论（5K评论）

- **AI模型**:

  - **主要品鉴模型**: [Qwen3-235B](https://modelscope.cn/models?q=Qwen3) 和 [GLM-4.6](https://modelscope.cn/models/Zhipuai/GLM-4.6) 通过ModelScope
  - **推荐模型**: DeepSeek-V3.1, Qwen3-235B-A22B-Instruct-2507, GLM-4.5
  - **嵌入模型**: [BGE-Large-ZH-v1.5](https://modelscope.cn/models/AI-ModelScope/bge-large-zh-v1.5) 通过SiliconFlow

- **API提供商**:

  - [SiliconFlow](https://siliconflow.cn/) 用于嵌入生成
  - [ModelScope](https://modelscope.cn/) 用于大语言模型访问

