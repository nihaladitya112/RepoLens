"""Tests for chat engine: query router, knowledge retriever, conversation memory, response formatter."""
import json
import pytest
from datetime import datetime, timezone, timedelta
from pathlib import Path
from unittest.mock import MagicMock, patch

from app.chat.query_router import QueryRouter
from app.chat.knowledge_retriever import KnowledgeRetriever
from app.chat.conversation_memory import ConversationMemory
from app.chat.response_formatter import ResponseFormatter
from app.models.chat_models import (
    QueryClassification, QueryCategory, CitationType,
    ChatMessage, ChatSession, KnowledgeFragment, Citation
)
from app.config.settings import Settings


class TestQueryRouter:
    def test_fallback_on_error(self, mock_llm):
        """If structured output fails, should fall back to GENERAL."""
        mock_llm.with_structured_output.side_effect = Exception("LLM error")
        
        router = QueryRouter(mock_llm)
        result = router.classify("How does authentication work?")
        
        assert isinstance(result, QueryClassification)
        assert result.category == QueryCategory.GENERAL
        assert result.requires_code_lookup is False

    @patch("app.chat.query_router.ChatPromptTemplate")
    def test_returns_classification(self, mock_prompt_template, mock_llm):
        """If LLM works, should return proper classification."""
        expected = QueryClassification(
            category=QueryCategory.ARCHITECTURE,
            sub_topics=["authentication", "middleware"],
            requires_code_lookup=True,
            requires_reinvestigation=False,
            relevant_agents=["ARCHITECTURE"]
        )
        
        # Make the prompt template return a mock whose __or__ (pipe) returns our mock chain
        mock_chain = MagicMock()
        mock_chain.invoke.return_value = expected
        
        mock_prompt = MagicMock()
        mock_prompt.__or__.return_value = mock_chain
        mock_prompt_template.from_messages.return_value = mock_prompt
        
        router = QueryRouter(mock_llm)
        result = router.classify("How does auth work?")
        
        assert isinstance(result, QueryClassification)
        assert result.category == QueryCategory.ARCHITECTURE


class TestKnowledgeRetriever:
    def test_retrieves_architecture_section(self, sample_analysis_result, sample_investigation_result):
        """For ARCHITECTURE category, should retrieve architecture explanation."""
        # Add an onboarding guide to the investigation result
        from app.models.onboarding_models import OnboardingGuide, OnboardingRole, RepositoryOverview, SetupGuide, ConfidenceIndicator
        guide = OnboardingGuide(
            role=OnboardingRole.FULL_STACK,
            repository_overview=RepositoryOverview(
                name="test", description="Test project",
                languages=["Python"], frameworks=["Flask"],
                architecture_style="MVC", statistics={}
            ),
            architecture_explanation="This is a Flask MVC application.",
            folder_guide=[], important_files=[], execution_flows=[],
            api_explorer=[], reading_order=[],
            setup_guide=SetupGuide(
                installation_steps=[], environment_variables=[],
                run_commands=[], testing_commands=[]
            ),
            documentation_gaps=[], confidence_indicators=[],
            mental_model="A Flask app", generated_at=datetime.now(timezone.utc)
        )
        
        # Reconstruct investigation result with guide
        from app.models.investigation_models import InvestigationResult
        result_with_guide = InvestigationResult(
            plan=sample_investigation_result.plan,
            agent_reports=sample_investigation_result.agent_reports,
            timeline=sample_investigation_result.timeline,
            started_at=sample_investigation_result.started_at,
            completed_at=sample_investigation_result.completed_at,
            duration_seconds=5.0,
            review_report=sample_investigation_result.review_report,
            onboarding_guide=guide
        )
        
        retriever = KnowledgeRetriever(max_fragments=5)
        classification = QueryClassification(
            category=QueryCategory.ARCHITECTURE,
            sub_topics=["architecture"],
            requires_code_lookup=False
        )
        
        fragments = retriever.retrieve(
            "What is the architecture?",
            classification,
            sample_analysis_result,
            result_with_guide
        )
        
        assert len(fragments) > 0
        assert any("Architecture" in f.section_name for f in fragments if f.section_name)

    def test_limits_fragments_to_max(self, sample_analysis_result, sample_investigation_result):
        """Should return at most max_fragments results."""
        retriever = KnowledgeRetriever(max_fragments=2)
        classification = QueryClassification(
            category=QueryCategory.GENERAL,
            sub_topics=["flask", "python", "main", "hello"],
            requires_code_lookup=True
        )
        
        fragments = retriever.retrieve(
            "Tell me about flask python main hello",
            classification,
            sample_analysis_result,
            sample_investigation_result
        )
        
        assert len(fragments) <= 2


class TestConversationMemory:
    def test_create_new_session(self, tmp_path):
        settings = Settings(chat_cache_dir=str(tmp_path / "chat"))
        memory = ConversationMemory(settings)
        
        session = memory.get_or_create_session(None, "test-repo")
        
        assert isinstance(session, ChatSession)
        assert session.repository_name == "test-repo"
        assert len(session.messages) == 0

    def test_add_messages_and_reload(self, tmp_path):
        settings = Settings(chat_cache_dir=str(tmp_path / "chat"))
        memory = ConversationMemory(settings)
        
        session = memory.get_or_create_session(None, "test-repo")
        
        msgs = [
            ChatMessage(role="user", content="Hello"),
            ChatMessage(role="assistant", content="Hi there!")
        ]
        updated = memory.add_messages(session, msgs)
        
        assert len(updated.messages) == 2
        
        # Reload
        reloaded = memory.load_session(updated.session_id, "test-repo")
        assert reloaded is not None
        assert len(reloaded.messages) == 2
        assert reloaded.messages[0].content == "Hello"

    def test_sliding_window(self, tmp_path):
        settings = Settings(
            chat_cache_dir=str(tmp_path / "chat"),
            chat_memory_window_size=3
        )
        memory = ConversationMemory(settings)
        session = memory.get_or_create_session(None, "test-repo")
        
        # Add 5 messages
        msgs = [ChatMessage(role="user", content=f"Message {i}") for i in range(5)]
        updated = memory.add_messages(session, msgs)
        
        # Should only keep the last 3
        assert len(updated.messages) == 3
        assert updated.messages[0].content == "Message 2"

    def test_get_session_history(self, tmp_path):
        settings = Settings(chat_cache_dir=str(tmp_path / "chat"))
        memory = ConversationMemory(settings)
        
        memory.get_or_create_session(None, "repo-a")
        memory.get_or_create_session(None, "repo-a")
        
        history = memory.get_session_history("repo-a")
        assert len(history) == 2

    def test_load_nonexistent_returns_none(self, tmp_path):
        settings = Settings(chat_cache_dir=str(tmp_path / "chat"))
        memory = ConversationMemory(settings)
        
        result = memory.load_session("nonexistent-id", "repo")
        assert result is None


class TestResponseFormatter:
    def test_formats_basic_response(self):
        formatter = ResponseFormatter()
        
        fragments = [
            KnowledgeFragment(
                source_type=CitationType.SECTION,
                content="Architecture explanation...",
                relevance_score=0.9,
                section_name="Architecture"
            ),
            KnowledgeFragment(
                source_type=CitationType.FINDING,
                content="Flask finding...",
                relevance_score=0.7,
                section_name="Flask Structure"
            )
        ]
        
        response = formatter.format_response("The answer is X.", fragments)
        
        assert response.answer == "The answer is X."
        assert len(response.citations) == 2
        assert response.citations[0].type == CitationType.SECTION
        assert "Architecture" in response.retrieved_sections

    def test_empty_fragments(self):
        formatter = ResponseFormatter()
        response = formatter.format_response("No data found.", [])
        
        assert response.answer == "No data found."
        assert len(response.citations) == 0
        assert response.confidence == 1.0
