# RepoLens 🔍

**AI-Powered Multi-Agent Codebase Onboarding Assistant**

RepoLens uses a team of specialized AI agents to investigate any codebase and generate a comprehensive, role-tailored onboarding guide. Upload a GitHub repo or ZIP file, and let RepoLens do the rest.

---

## 🎯 What It Does

1. **Ingests** any repository (GitHub URL or ZIP upload)
2. **Analyzes** the codebase statically — tech stack, architecture, APIs, dependencies, environment variables
3. **Dispatches AI agents** (Architecture, Execution Flow, API/Data, Setup) that read code and investigate
4. **Reviews findings** with an automated reviewer agent for quality control
5. **Synthesizes** a personalized onboarding guide based on your role (Backend, Frontend, Full Stack, QA, DevOps)
6. **Enables chat** — ask follow-up questions about the repo, with on-demand re-investigation

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────┐
│                    Streamlit UI                         │
├─────────────────────────────────────────────────────────┤
│              LangGraph Orchestration                    │
│  ┌──────────┐  ┌──────────────────────────────────┐     │
│  │Supervisor│──│ Architecture │ Execution │ API  │ Setup│
│  │  Agent   │  │   Agent      │Flow Agent │Agent │Agent │
│  └──────────┘  └──────────────────────────────────┘     │
│       │                    │                            │
│  ┌──────────┐        ┌──────────┐                      │
│  │ Reviewer │───────→│Synthesizer│                      │
│  │  Agent   │        │  Agent    │                      │
│  └──────────┘        └──────────┘                      │
├─────────────────────────────────────────────────────────┤
│ Static Analysis │ Chat Engine │ Knowledge Retrieval     │
├─────────────────────────────────────────────────────────┤
│           Ollama / LLM Backend (Tool-Calling)          │
└─────────────────────────────────────────────────────────┘
```

## 🚀 Quick Start

### Prerequisites

- **Python 3.10+**
- **Ollama** running locally (`http://127.0.0.1:11434`) or access to an Ollama Cloud endpoint
- **Git** (for GitHub repository cloning)

### Installation

```bash
# Clone this repo
git clone https://github.com/zgander/ai-orchestration-agent-system.git
cd ai-orchestration-agent-system

# Create & activate virtual environment
python -m venv venv
source venv/bin/activate  # macOS/Linux
# venv\Scripts\activate   # Windows

# Install dependencies
pip install -r requirements.txt
```

### Configuration

```bash
# Copy environment template
cp .env.example .env
```

Edit `.env` with your settings:

| Variable | Default | Description |
|----------|---------|-------------|
| `REPOLENS_LLM_PROVIDER` | `ollama` | LLM backend (`ollama`) |
| `REPOLENS_OLLAMA_MODEL` | `qwen2.5:7b` | Ollama model name |
| `REPOLENS_OLLAMA_BASE_URL` | `http://127.0.0.1:11434` | Ollama endpoint |
| `REPOLENS_TEMPERATURE` | `0` | LLM temperature |
| `REPOLENS_MAX_TOKENS` | `2048` | Max tokens per LLM call |
| `REPOLENS_AGENT_MAX_ITERATIONS` | `10` | Max tool-calling iterations per agent |
| `REPOLENS_PARALLEL_EXECUTION` | `true` | Run agents in parallel (fan-out/fan-in) |
| `REPOLENS_LOG_LEVEL` | `INFO` | Logging level |

### Run

```bash
streamlit run app/ui/streamlit_app.py
```

Open `http://localhost:8501` in your browser.

## 🧩 Project Structure

```
app/
├── agents/              # AI agent implementations
│   ├── base_agent.py    # Base class with retry logic, tool-calling
│   ├── supervisor_agent.py
│   ├── architecture_agent.py
│   ├── execution_flow_agent.py
│   ├── api_data_agent.py
│   ├── setup_agent.py
│   ├── reviewer_agent.py
│   ├── synthesizer_agent.py
│   ├── chat_agent.py
│   └── prompts/         # System & task prompts for each agent
├── analysis/            # Static analysis modules
│   ├── tree_builder.py
│   ├── stack_detector.py
│   ├── entry_detector.py
│   ├── api_detector.py
│   ├── env_detector.py
│   ├── dependency_graph.py
│   ├── symbol_index.py
│   └── gap_detector.py
├── chat/                # Chat engine
│   ├── query_router.py
│   ├── knowledge_retriever.py
│   ├── conversation_memory.py
│   ├── response_formatter.py
│   └── reinvestigation_service.py
├── config/              # Settings (Pydantic)
├── graph/               # LangGraph workflows
│   ├── workflow.py      # Investigation workflow (fan-out/fan-in)
│   ├── chat_workflow.py # Chat turn workflow
│   ├── state.py / chat_state.py
│   └── nodes.py / chat_nodes.py
├── models/              # Pydantic data models
├── services/            # Business logic services
│   ├── repository_service.py
│   ├── investigation_service.py
│   ├── chat_service.py
│   ├── github_service.py
│   └── zip_service.py
├── tools/               # LangChain tools for agents
│   ├── repository_tools.py
│   ├── analysis_tools.py
│   └── knowledge_tools.py
├── ui/                  # Streamlit UI
│   ├── streamlit_app.py
│   ├── components/      # UI components
│   └── styles/          # Custom CSS
└── utils/               # Utilities (logger, file_utils, llm_factory)
```

## 🔬 How It Works

### Phase 1: Static Analysis
Parses the repository for tech stack, entry points, APIs, dependencies, environment variables, and symbol index — all without LLM calls.

### Phase 2: AI Investigation
The **Supervisor Agent** creates an investigation plan. Four specialist agents run in parallel (or sequentially), each using tool-calling to read files, search symbols, and analyze the codebase.

### Phase 3: Review & Synthesis
The **Reviewer Agent** validates findings (auto-rejects low-confidence or evidence-free claims). Rejected findings are re-dispatched to the original agent for revision. The **Synthesizer Agent** then generates a role-tailored onboarding guide.

### Phase 4: Chat
Ask follow-up questions about the repo. The chat engine classifies your query, retrieves relevant knowledge fragments, and can trigger targeted re-investigation if needed.

## 🧪 Testing

```bash
python -m pytest tests/ -v --cov=app --cov-report=term-missing
```

## 📝 License

This project was created for the Tally Hackathon.
