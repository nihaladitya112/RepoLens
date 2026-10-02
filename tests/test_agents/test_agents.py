"""Tests for agent-level logic: supervisor, reviewer, base agent error handling."""
import json
import uuid
import pytest
from datetime import datetime, timezone
from unittest.mock import MagicMock, patch, PropertyMock

from app.agents.supervisor_agent import SupervisorAgent
from app.agents.reviewer_agent import ReviewerAgent
from app.agents.base_agent import BaseAgent
from app.models.investigation_models import (
    AgentType, AgentStatus, AgentFinding, AgentReport,
    InvestigationPlan, InvestigationTask, Evidence, SupervisorPlanOutput,
    FindingsOutput
)
from app.models.review_models import ReviewReport, ReviewVerdict, FindingReview
from app.config.settings import Settings


class TestSupervisorAgent:
    def test_creates_plan_with_all_agent_types(self, mock_llm, sample_analysis_result):
        """Even if the LLM returns nothing, the supervisor should guarantee all 4 agent types."""
        # Make structured output return empty
        mock_llm.invoke.return_value = SupervisorPlanOutput(
            strategy="Test Strategy",
            tasks=[]
        )
        
        agent = SupervisorAgent(mock_llm)
        plan = agent.create_plan(
            "test-project",
            sample_analysis_result.model_dump_json(),
            "Full Stack Developer",
            "How does this work?"
        )
        
        assert isinstance(plan, InvestigationPlan)
        assert len(plan.tasks) >= 4
        assigned_types = {t.agent_type for t in plan.tasks}
        assert AgentType.ARCHITECTURE in assigned_types
        assert AgentType.EXECUTION_FLOW in assigned_types
        assert AgentType.API_DATA in assigned_types
        assert AgentType.SETUP in assigned_types

    def test_fallback_on_exception(self, mock_llm, sample_analysis_result):
        """If structured output parsing fails, should still return a valid plan."""
        mock_llm.with_structured_output.side_effect = Exception("Parse error")
        
        agent = SupervisorAgent(mock_llm)
        plan = agent.create_plan(
            "test-project",
            sample_analysis_result.model_dump_json(),
            "Backend Developer",
            ""
        )
        
        assert isinstance(plan, InvestigationPlan)
        assert len(plan.tasks) == 4
        assert "Fallback" in plan.strategy


class TestReviewerAgent:
    def test_auto_rejects_no_evidence(self, mock_llm):
        """Findings without evidence should be auto-rejected when evidence_required=True."""
        settings = Settings(evidence_required=True, min_confidence_threshold=0.0)
        agent = ReviewerAgent(mock_llm, settings)
        
        finding = AgentFinding(
            title="No Evidence Finding",
            description="This has no evidence.",
            evidence=[],
            confidence=0.9,
            category="Test"
        )
        
        reviews = agent.review_findings_batch([(AgentType.ARCHITECTURE, finding)])
        
        assert len(reviews) == 1
        assert reviews[0].verdict == ReviewVerdict.REJECTED
        assert "No evidence" in reviews[0].reason

    def test_auto_rejects_low_confidence(self, mock_llm):
        """Findings below confidence threshold should be auto-rejected."""
        settings = Settings(evidence_required=False, min_confidence_threshold=0.5)
        agent = ReviewerAgent(mock_llm, settings)
        
        finding = AgentFinding(
            title="Low Confidence",
            description="Very uncertain.",
            evidence=[Evidence(
                source_tool="test", content="test", relevance="test"
            )],
            confidence=0.1,
            category="Test"
        )
        
        reviews = agent.review_findings_batch([(AgentType.SETUP, finding)])
        
        assert len(reviews) == 1
        assert reviews[0].verdict == ReviewVerdict.REJECTED
        assert "below minimum threshold" in reviews[0].reason

    def test_review_all_reports_empty(self, mock_llm):
        """Reviewing empty reports should return a valid empty ReviewReport."""
        settings = Settings()
        agent = ReviewerAgent(mock_llm, settings)
        
        report = agent.review_all_reports({})
        
        assert isinstance(report, ReviewReport)
        assert report.total_approved == 0
        assert report.total_rejected == 0
        assert report.overall_confidence == 0.0


class TestBaseAgentRetry:
    def test_is_retryable_identifies_connection_errors(self, test_settings):
        """The retry logic should identify connection errors as retryable."""
        # Create a minimal concrete subclass for testing
        class TestAgent(BaseAgent):
            def get_system_prompt(self):
                return "Test"
            def get_task_prompt(self, tasks, context):
                return "Test"
        
        agent = TestAgent(AgentType.ARCHITECTURE, MagicMock(), [], test_settings)
        
        assert agent._is_retryable_error(Exception("Connection refused")) is True
        assert agent._is_retryable_error(Exception("Request timeout")) is True
        assert agent._is_retryable_error(Exception("503 Service Unavailable")) is True
        assert agent._is_retryable_error(Exception("rate limit exceeded")) is True

    def test_is_not_retryable_for_logic_errors(self, test_settings):
        """Logic errors should not trigger retry."""
        class TestAgent(BaseAgent):
            def get_system_prompt(self):
                return "Test"
            def get_task_prompt(self, tasks, context):
                return "Test"
        
        agent = TestAgent(AgentType.ARCHITECTURE, MagicMock(), [], test_settings)
        
        assert agent._is_retryable_error(Exception("Invalid JSON")) is False
        assert agent._is_retryable_error(Exception("KeyError: 'missing'")) is False
        assert agent._is_retryable_error(ValueError("bad value")) is False

    def test_run_returns_failed_on_error(self, test_settings):
        """If agent execution fails entirely, should return FAILED status."""
        class TestAgent(BaseAgent):
            def get_system_prompt(self):
                return "Test"
            def get_task_prompt(self, tasks, context):
                return "Test"
        
        mock_llm = MagicMock()
        agent = TestAgent(AgentType.ARCHITECTURE, mock_llm, [], test_settings)
        
        # Patch create_tool_calling_agent to raise
        with patch("app.agents.base_agent.create_tool_calling_agent", side_effect=Exception("boom")):
            task = InvestigationTask(
                task_id="t1", agent_type=AgentType.ARCHITECTURE,
                description="test", status=AgentStatus.IDLE,
                created_at=datetime.now(timezone.utc)
            )
            report = agent.run([task], {"repository_name": "test"})
        
        assert report.status == AgentStatus.FAILED
        assert report.error is not None
