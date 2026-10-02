"""
Shared test fixtures for the RepoLens test suite.
"""
import json
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Any
from unittest.mock import MagicMock, patch

import pytest

from app.config.settings import Settings
from app.models.repository import RepositoryInfo, RepositorySource, SourceType
from app.models.analysis_models import (
    AnalysisResult, RepositoryTree, FileNode, TechStack, TechStackItem,
    TechCategory, EntryPoint, APIEndpoint, EnvVariable,
    DependencyGraphModel, DependencyEdge, SymbolIndex, Symbol, SymbolKind,
    RepositoryStatistics
)
from app.models.investigation_models import (
    AgentType, AgentStatus, AgentFinding, AgentReport,
    InvestigationPlan, InvestigationTask, InvestigationResult,
    TimelineEvent, Evidence, ToolResult
)
from app.models.review_models import ReviewReport, FindingReview, ReviewVerdict
from app.models.onboarding_models import (
    OnboardingGuide, OnboardingRole, RepositoryOverview,
    FolderExplanation, ImportantFile, ExecutionFlow,
    APIEndpointGuide, ReadingOrderDay, SetupGuide,
    ConfidenceIndicator, DocumentationGap
)
from app.models.chat_models import (
    ChatMessage, ChatSession, ChatResponse, Citation, CitationType,
    QueryClassification, QueryCategory, KnowledgeFragment
)


# ---------------------------------------------------------------------------
# Fixtures: Settings
# ---------------------------------------------------------------------------

@pytest.fixture
def test_settings():
    """Return a Settings instance with defaults suitable for testing."""
    return Settings(
        log_level="WARNING",
        agent_max_iterations=3,
        agent_timeout_seconds=30,
        parallel_execution=False,
        max_parallel_agents=1,
        max_repo_size_mb=50,
        enable_reinvestigation=False,
    )


# ---------------------------------------------------------------------------
# Fixtures: Temporary repository directory
# ---------------------------------------------------------------------------

@pytest.fixture
def sample_repo(tmp_path):
    """Create a small fixture repo directory with realistic files."""
    # Root files
    (tmp_path / "README.md").write_text("# My Project\nA test project.")
    (tmp_path / "requirements.txt").write_text("flask>=2.0\npytest\n")
    (tmp_path / ".env").write_text("DATABASE_URL=postgres://localhost/db\nSECRET_KEY=abc123\n")
    (tmp_path / ".gitignore").write_text("__pycache__/\n*.pyc\n.env\n")

    # Python source
    src = tmp_path / "app"
    src.mkdir()
    (src / "__init__.py").write_text("")
    (src / "main.py").write_text(
        "from flask import Flask\n"
        "app = Flask(__name__)\n\n"
        "@app.route('/hello', methods=['GET'])\n"
        "def hello():\n"
        "    return 'Hello World'\n\n"
        "if __name__ == '__main__':\n"
        "    app.run()\n"
    )
    (src / "utils.py").write_text(
        "import os\n\n"
        "def get_env(key: str) -> str:\n"
        "    return os.environ.get(key, '')\n"
    )

    models = src / "models"
    models.mkdir()
    (models / "__init__.py").write_text("")
    (models / "user.py").write_text(
        "class User:\n"
        "    def __init__(self, name: str):\n"
        "        self.name = name\n"
    )

    # Tests directory
    tests = tmp_path / "tests"
    tests.mkdir()
    (tests / "test_main.py").write_text(
        "def test_hello():\n"
        "    assert True\n"
    )

    # Node modules (should be ignored)
    nm = tmp_path / "node_modules"
    nm.mkdir()
    (nm / "package.json").write_text("{}")

    return tmp_path


# ---------------------------------------------------------------------------
# Fixtures: Repository models
# ---------------------------------------------------------------------------

@pytest.fixture
def sample_repo_info(sample_repo):
    return RepositoryInfo(
        name="test-project",
        source=RepositorySource(source_type=SourceType.ZIP, local_path=str(sample_repo)),
        root_path=str(sample_repo),
        cloned_at=datetime.now(timezone.utc),
        size_bytes=4096
    )


@pytest.fixture
def sample_tree():
    return RepositoryTree(
        root=FileNode(
            name="test-project", path="/tmp/test-project", is_dir=True,
            size=4096, depth=0, children=[
                FileNode(name="app", path="/tmp/test-project/app", is_dir=True,
                         size=2048, depth=1, children=[
                    FileNode(name="main.py", path="/tmp/test-project/app/main.py",
                             is_dir=False, size=256, depth=2),
                    FileNode(name="utils.py", path="/tmp/test-project/app/utils.py",
                             is_dir=False, size=128, depth=2),
                ]),
                FileNode(name="README.md", path="/tmp/test-project/README.md",
                         is_dir=False, size=64, depth=1),
            ]
        ),
        total_files=3,
        total_dirs=2,
        max_depth=2
    )


@pytest.fixture
def sample_tech_stack():
    return TechStack(items=[
        TechStackItem(name="Python", category=TechCategory.LANGUAGE,
                      confidence=1.0, evidence_files=["app/main.py", "app/utils.py"]),
        TechStackItem(name="Flask", category=TechCategory.FRAMEWORK,
                      confidence=0.9, evidence_files=["app/main.py"]),
    ])


@pytest.fixture
def sample_analysis_result(sample_repo_info, sample_tree, sample_tech_stack):
    return AnalysisResult(
        repository_info=sample_repo_info,
        tree=sample_tree,
        tech_stack=sample_tech_stack,
        entry_points=[
            EntryPoint(file_path="app/main.py", line_number=8,
                       pattern="__main__", confidence=1.0,
                       description="Flask app entry point")
        ],
        api_endpoints=[
            APIEndpoint(method="GET", path="/hello", handler_name="hello",
                        file_path="app/main.py", line_number=4, framework="Flask")
        ],
        env_variables=[
            EnvVariable(name="DATABASE_URL", file_path=".env",
                        line_number=1, access_method="dotenv"),
            EnvVariable(name="SECRET_KEY", file_path=".env",
                        line_number=2, access_method="dotenv"),
        ],
        dependency_graph=DependencyGraphModel(
            nodes=["app/main.py", "app/utils.py"],
            edges=[DependencyEdge(source_file="app/main.py",
                                  target_file="flask", import_name="Flask")],
            connected_components=1,
            most_connected=["app/main.py"]
        ),
        symbol_index=SymbolIndex(symbols=[
            Symbol(name="hello", kind=SymbolKind.FUNCTION,
                   file_path="app/main.py", line_number=5),
            Symbol(name="User", kind=SymbolKind.CLASS,
                   file_path="app/models/user.py", line_number=1),
            Symbol(name="get_env", kind=SymbolKind.FUNCTION,
                   file_path="app/utils.py", line_number=3),
        ]),
        statistics=RepositoryStatistics(
            total_files=3, total_dirs=2, total_source_files=2,
            languages_breakdown={"Python": 2},
            largest_dirs={"app": 2048}
        ),
        analysed_at=datetime.now(timezone.utc),
        duration_seconds=0.5
    )


# ---------------------------------------------------------------------------
# Fixtures: Investigation models
# ---------------------------------------------------------------------------

@pytest.fixture
def sample_findings():
    return [
        AgentFinding(
            title="Flask Application Structure",
            description="The project uses Flask with a single app module.",
            evidence=[Evidence(
                source_tool="read_file", file_path="app/main.py",
                content="from flask import Flask", relevance="Proves Flask usage"
            )],
            confidence=0.9, category="Architecture"
        ),
        AgentFinding(
            title="Entry Point",
            description="The application starts from main.py.",
            evidence=[], confidence=0.7, category="Setup"
        ),
    ]


@pytest.fixture
def sample_agent_report(sample_findings):
    return AgentReport(
        agent_type=AgentType.ARCHITECTURE,
        status=AgentStatus.COMPLETED,
        tasks=[],
        findings=sample_findings,
        tool_calls=[
            ToolResult(tool_name="read_file",
                       input_args={"file_path": "app/main.py"},
                       output="from flask import Flask...",
                       success=True, duration_seconds=0.1)
        ],
        reasoning_steps=["Used tool read_file"],
        started_at=datetime.now(timezone.utc),
        completed_at=datetime.now(timezone.utc),
    )


@pytest.fixture
def sample_investigation_result(sample_agent_report):
    plan = InvestigationPlan(
        repository_name="test-project",
        tasks=[],
        strategy="Standard Investigation",
        created_at=datetime.now(timezone.utc)
    )
    return InvestigationResult(
        plan=plan,
        agent_reports={AgentType.ARCHITECTURE: sample_agent_report},
        timeline=[
            TimelineEvent(
                timestamp=datetime.now(timezone.utc),
                agent_type=AgentType.SUPERVISOR,
                event="Plan created"
            )
        ],
        started_at=datetime.now(timezone.utc),
        completed_at=datetime.now(timezone.utc),
        duration_seconds=5.0,
        review_report=ReviewReport(
            reviews=[], total_approved=0, total_rejected=0,
            total_uncertain=0, overall_confidence=0.0,
            revision_count=0, reviewed_at=datetime.now(timezone.utc)
        ),
        onboarding_guide=None
    )


# ---------------------------------------------------------------------------
# Fixtures: Mock LLM
# ---------------------------------------------------------------------------

@pytest.fixture
def mock_llm():
    """Return a MagicMock that acts like a LangChain ChatModel."""
    llm = MagicMock()
    # Default: return a simple message with .content
    response = MagicMock()
    response.content = "This is a mock LLM response."
    llm.invoke.return_value = response
    llm.with_structured_output.return_value = llm
    return llm
