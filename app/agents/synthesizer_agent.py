import json
import signal
import threading
from datetime import datetime, timezone
from typing import Dict, List, Any, Optional

from langchain_core.messages import SystemMessage
from langchain_core.prompts import ChatPromptTemplate

from app.models.investigation_models import AgentType, AgentFinding
from app.models.analysis_models import AnalysisResult
from app.models.review_models import ReviewReport
from app.models.onboarding_models import (
    OnboardingGuide, OnboardingRole, RepositoryOverview, FolderExplanation,
    ImportantFile, ExecutionFlow, APIEndpointGuide, ReadingOrderDay,
    SetupGuide, ConfidenceIndicator
)
from app.agents.prompts.synthesizer_prompt import (
    SYNTHESIZER_SYSTEM_PROMPT, build_overview_prompt, build_architecture_prompt,
    build_folder_guide_prompt, build_execution_flow_prompt,
    build_reading_order_prompt, build_setup_guide_prompt
)
from app.analysis.gap_detector import GapDetector
from app.config.settings import Settings
from app.utils.logger import get_logger

logger = get_logger(__name__)


# Structured Output Models for Sub-prompts
# These are intentionally kept FLAT and simple so that small LLMs (e.g. llama3.2:3b)
# can reliably produce valid JSON. Complex nested Pydantic schemas cause small models
# to hang or produce malformed output with structured_output.
from pydantic import BaseModel, Field

class OverviewOutput(BaseModel):
    description: str = Field(description="A short description of what this project does")
    languages: List[str] = Field(description="Programming languages used")
    frameworks: List[str] = Field(description="Frameworks used")
    architecture_style: str = Field(description="e.g. MVC, Microservices, Monolith")
    database: Optional[str] = Field(None, description="Database used, if any")
    testing_framework: Optional[str] = Field(None, description="Testing framework used, if any")

class ArchitectureOutput(BaseModel):
    explanation: str = Field(description="High-level architecture explanation")
    diagram: Optional[str] = Field(None, description="Mermaid diagram string, if applicable")

class SimpleFolderEntry(BaseModel):
    path: str = Field(description="Folder path")
    purpose: str = Field(description="What this folder contains")
    importance: str = Field(description="high, medium, or low")
    read_first: bool = Field(description="Should a new dev read this first?")

class SimpleFileEntry(BaseModel):
    rank: int = Field(description="Importance rank (1 = most important)")
    file_path: str = Field(description="Path to the file")
    purpose: str = Field(description="What this file does")
    why_it_matters: str = Field(description="Why this file is important")

class FolderGuideOutput(BaseModel):
    folders: List[SimpleFolderEntry] = Field(description="Key folders in the project")
    important_files: List[SimpleFileEntry] = Field(description="Top 5 important files")

class SimpleFlowStep(BaseModel):
    step: str = Field(description="Step name")
    detail: str = Field(description="What happens in this step")

class SimpleExecutionFlow(BaseModel):
    name: str = Field(description="Name of this execution flow")
    steps: List[SimpleFlowStep] = Field(description="Steps in this flow")

class ExecutionFlowsOutput(BaseModel):
    flows: List[SimpleExecutionFlow] = Field(description="Execution flows in the application")

class SimpleReadingDay(BaseModel):
    day: int = Field(description="Day number")
    theme: str = Field(description="Theme for this day")
    topics: List[str] = Field(description="Topics to cover")
    files: List[str] = Field(description="Files to read")

class ReadingOrderOutput(BaseModel):
    days: List[SimpleReadingDay] = Field(description="Day-by-day reading order")

class SimpleSetupGuide(BaseModel):
    installation_steps: List[str] = Field(description="Steps to install the project")
    environment_variables: List[str] = Field(description="Required environment variable names")
    run_commands: List[str] = Field(description="Commands to run the project")
    testing_commands: List[str] = Field(description="Commands to run tests")

class SetupGuideOutput(BaseModel):
    setup: SimpleSetupGuide = Field(description="Setup guide for the project")

# --- Combined Output Models (reduces 6 LLM calls → 3) ---
class OverviewAndArchitectureOutput(BaseModel):
    """Combined extraction: Overview + Architecture in a single LLM call."""
    description: str = Field(description="A short description of what this project does")
    languages: List[str] = Field(description="Programming languages used")
    frameworks: List[str] = Field(description="Frameworks used")
    architecture_style: str = Field(description="e.g. MVC, Microservices, Monolith")
    database: Optional[str] = Field(None, description="Database used, if any")
    testing_framework: Optional[str] = Field(None, description="Testing framework used, if any")
    architecture_explanation: str = Field(description="High-level architecture explanation")
    architecture_diagram: Optional[str] = Field(None, description="Mermaid diagram string, if applicable")

class NavigationOutput(BaseModel):
    """Combined extraction: Folder Guide + Reading Order in a single LLM call."""
    folders: List[SimpleFolderEntry] = Field(description="Key folders in the project")
    important_files: List[SimpleFileEntry] = Field(description="Top 5 important files")
    days: List[SimpleReadingDay] = Field(description="Day-by-day reading order")

class ExecutionAndSetupOutput(BaseModel):
    """Combined extraction: Execution Flows + Setup Guide in a single LLM call."""
    flows: List[SimpleExecutionFlow] = Field(description="Execution flows in the application")
    installation_steps: List[str] = Field(description="Steps to install the project")
    environment_variables: List[str] = Field(description="Required environment variable names")
    run_commands: List[str] = Field(description="Commands to run the project")
    testing_commands: List[str] = Field(description="Commands to run tests")



class SynthesizerAgent:
    # Per-extraction timeout in seconds (reduced from 300 — if the LLM can't
    # finish in 2 minutes it's likely stuck on the structured output schema)
    EXTRACT_TIMEOUT_SECONDS = 120

    def __init__(self, llm, settings: Settings):
        self.llm = llm
        self.settings = settings
        self.gap_detector = GapDetector(settings)

    def _extract(self, prompt: str, output_model, step_name: str = ""):
        """Run a single structured LLM extraction with a timeout.

        Uses a background thread so that if the LLM hangs (common with
        small models + complex structured output), we don't block the
        entire synthesis pipeline forever.
        """
        label = step_name or output_model.__name__
        logger.info(f"[Synthesizer] Starting extraction: {label}")

        result_container = [None]
        error_container = [None]

        def _run():
            try:
                structured_llm = self.llm.with_structured_output(output_model)
                extraction_prompt = ChatPromptTemplate.from_messages([
                    SystemMessage(content=SYNTHESIZER_SYSTEM_PROMPT),
                    ("human", "{text}")
                ])
                extractor = extraction_prompt | structured_llm
                result_container[0] = extractor.invoke({"text": prompt})
            except Exception as e:
                error_container[0] = e

        thread = threading.Thread(target=_run, daemon=True)
        thread.start()
        thread.join(timeout=self.EXTRACT_TIMEOUT_SECONDS)

        if thread.is_alive():
            logger.error(
                f"[Synthesizer] Extraction TIMED OUT after {self.EXTRACT_TIMEOUT_SECONDS}s: {label}. "
                f"The LLM may be struggling with the structured output schema. Skipping this section."
            )
            return None

        if error_container[0] is not None:
            logger.error(f"[Synthesizer] Extraction FAILED for {label}: {error_container[0]}")
            return None

        logger.info(f"[Synthesizer] Extraction completed: {label}")
        return result_container[0]

    def synthesize(
        self,
        approved_findings: Dict[AgentType, List[AgentFinding]],
        review_report: ReviewReport,
        analysis_result: AnalysisResult,
        role: OnboardingRole
    ) -> OnboardingGuide:
        logger.info(f"Synthesizer generating onboarding guide for {role.value}")
        
        # Format findings for prompt
        findings_text = ""
        for agent_type, findings in approved_findings.items():
            findings_text += f"\n--- {agent_type.value} ---\n"
            for f in findings:
                findings_text += f"Title: {f.title}\nDescription: {f.description}\n\n"

        from concurrent.futures import ThreadPoolExecutor
        from app.agents.prompts.synthesizer_prompt import (
            build_overview_and_architecture_prompt,
            build_navigation_prompt,
            build_execution_and_setup_prompt,
        )
        
        # 3 combined extractions instead of 6 separate ones
        overview_arch_data = None
        navigation_data = None
        exec_setup_data = None

        def extract_overview_and_architecture():
            nonlocal overview_arch_data
            logger.info("[Synthesizer] Generating Overview + Architecture (combined)...")
            prompt = build_overview_and_architecture_prompt(
                findings=findings_text,
                analysis_data=analysis_result.model_dump_json(include={'tech_stack', 'statistics'}),
                role=role.value
            )
            overview_arch_data = self._extract(prompt, OverviewAndArchitectureOutput, "Overview+Architecture")

        def extract_navigation():
            nonlocal navigation_data
            logger.info("[Synthesizer] Generating Folder Guide + Reading Order (combined)...")
            prompt = build_navigation_prompt(
                findings=findings_text,
                analysis_data=analysis_result.tree.model_dump_json(include={'root'}),
                role=role.value
            )
            navigation_data = self._extract(prompt, NavigationOutput, "Navigation")
            
        def extract_execution_and_setup():
            nonlocal exec_setup_data
            logger.info("[Synthesizer] Generating Execution Flows + Setup Guide (combined)...")
            prompt = build_execution_and_setup_prompt(
                findings=findings_text,
                analysis_data=analysis_result.model_dump_json(include={'env_variables'}),
                role=role.value
            )
            exec_setup_data = self._extract(prompt, ExecutionAndSetupOutput, "Execution+Setup")

        logger.info(f"Synthesizer running 3 combined extractions (parallel: {self.settings.parallel_execution})...")
        max_workers = 3 if self.settings.parallel_execution else 1
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = [
                executor.submit(extract_overview_and_architecture),
                executor.submit(extract_navigation),
                executor.submit(extract_execution_and_setup),
            ]
            for future in futures:
                future.result()  # Wait for all to complete
                
        # 1. Overview (from combined Overview+Architecture extraction)
        repo_overview = RepositoryOverview(
            name=analysis_result.repository_info.name,
            description=overview_arch_data.description if overview_arch_data else "Failed to generate description.",
            languages=overview_arch_data.languages if overview_arch_data else [],
            frameworks=overview_arch_data.frameworks if overview_arch_data else [],
            architecture_style=overview_arch_data.architecture_style if overview_arch_data else "Unknown",
            database=overview_arch_data.database if overview_arch_data else None,
            testing_framework=overview_arch_data.testing_framework if overview_arch_data else None,
            statistics=analysis_result.statistics.model_dump()
        )

        # 2. Folders and Files (from combined Navigation extraction)
        folder_guide = []
        if navigation_data and navigation_data.folders:
            for entry in navigation_data.folders:
                folder_guide.append(FolderExplanation(
                    path=entry.path,
                    purpose=entry.purpose,
                    importance=entry.importance,
                    read_first=entry.read_first,
                    evidence=[]
                ))

        important_files = []
        if navigation_data and navigation_data.important_files:
            for entry in navigation_data.important_files:
                important_files.append(ImportantFile(
                    rank=entry.rank,
                    file_path=entry.file_path,
                    purpose=entry.purpose,
                    why_it_matters=entry.why_it_matters,
                    dependencies=[],
                    evidence=[]
                ))

        # 3. Execution Flows (from combined Execution+Setup extraction)
        execution_flows = []
        if exec_setup_data and exec_setup_data.flows:
            for flow in exec_setup_data.flows:
                execution_flows.append(ExecutionFlow(
                    name=flow.name,
                    steps=[{"step": s.step, "detail": s.detail} for s in flow.steps],
                    evidence=[]
                ))

        # 4. API Explorer (Deterministic from AnalysisResult + Findings)
        # LLM extraction for this is often lossy, so we combine deterministically
        api_guide = []
        for api in analysis_result.api_endpoints:
            api_guide.append(APIEndpointGuide(
                method=api.method,
                path=api.path,
                purpose=f"Endpoint handled by {api.handler_name}",
                handler_file=api.file_path,
                handler_function=api.handler_name,
                evidence=[]
            ))

        # 5. Reading Order (from combined Navigation extraction)
        reading_order = []
        if navigation_data and navigation_data.days:
            for day in navigation_data.days:
                reading_order.append(ReadingOrderDay(
                    day=day.day,
                    theme=day.theme,
                    topics=day.topics,
                    files=day.files
                ))

        # 6. Setup Guide (from combined Execution+Setup extraction)
        setup_guide = SetupGuide(
            installation_steps=[], environment_variables=[], run_commands=[], testing_commands=[]
        )
        if exec_setup_data:
            setup_guide = SetupGuide(
                installation_steps=exec_setup_data.installation_steps,
                environment_variables=[{"name": v} for v in exec_setup_data.environment_variables],
                run_commands=[{"command": c} for c in exec_setup_data.run_commands],
                testing_commands=exec_setup_data.testing_commands,
                evidence=[]
            )

        # 7. Documentation Gaps
        logger.info("[Synthesizer] Detecting documentation gaps...")
        gaps = self.gap_detector.detect(
            root_path=analysis_result.repository_info.root_path,
            analysis_result=analysis_result
        )

        # 8. Confidence Indicators
        conf_indicators = [
            ConfidenceIndicator(section="Overall Review", confidence=review_report.overall_confidence)
        ]

        # Assemble Final Guide
        logger.info("[Synthesizer] Assembling final onboarding guide...")
        return OnboardingGuide(
            role=role,
            repository_overview=repo_overview,
            architecture_explanation=overview_arch_data.architecture_explanation if overview_arch_data else "Failed to generate.",
            architecture_diagram=overview_arch_data.architecture_diagram if overview_arch_data and self.settings.enable_mermaid_diagrams else None,
            folder_guide=folder_guide,
            important_files=important_files,
            execution_flows=execution_flows,
            api_explorer=api_guide,
            reading_order=reading_order,
            setup_guide=setup_guide,
            documentation_gaps=gaps,
            confidence_indicators=conf_indicators,
            mental_model=repo_overview.description,
            generated_at=datetime.now(timezone.utc)
        )

