import json
import time
from abc import ABC, abstractmethod
from typing import List, Dict, Any
from datetime import datetime, timezone
import traceback
import re

from langchain_classic.agents import AgentExecutor, create_tool_calling_agent
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.messages import SystemMessage

from app.models.investigation_models import (
    AgentType, AgentStatus, InvestigationTask, AgentFinding, AgentReport, ToolResult, FindingsOutput
)
from app.config.settings import Settings
from app.utils.logger import get_logger

logger = get_logger(__name__)

class BaseAgent(ABC):
    def __init__(self, agent_type: AgentType, llm, tools: list, settings: Settings):
        self.agent_type = agent_type
        self.llm = llm
        self.tools = tools
        self.settings = settings

    @abstractmethod
    def get_system_prompt(self) -> str:
        pass

    @abstractmethod
    def get_task_prompt(self, tasks: List[InvestigationTask], context: Dict[str, Any]) -> str:
        pass

    MAX_RETRIES = 2
    RETRY_BASE_DELAY = 2  # seconds

    def _is_retryable_error(self, error: Exception) -> bool:
        """Check if an error is transient and worth retrying."""
        err_str = str(error).lower()
        return any(keyword in err_str for keyword in [
            "connection", "unreachable", "failed to connect",
            "timeout", "timed out", "temporarily unavailable",
            "502", "503", "504", "rate limit"
        ])

    def run(self, tasks: List[InvestigationTask], context: Dict[str, Any]) -> AgentReport:
        started_at = datetime.now(timezone.utc)
        tool_calls_record = []
        reasoning_steps = []
        findings = []
        status = AgentStatus.RUNNING
        error_msg = None

        logger.info(f"{self.agent_type.value} started with {len(tasks)} tasks.")

        try:
            # We use tool-calling agent, it's more reliable than pure text ReAct
            prompt = ChatPromptTemplate.from_messages([
                SystemMessage(content=self.get_system_prompt()),
                ("human", "{input}"),
                ("placeholder", "{agent_scratchpad}"),
            ])

            agent = create_tool_calling_agent(self.llm, self.tools, prompt)
            
            agent_executor = AgentExecutor(
                agent=agent, 
                tools=self.tools, 
                verbose=True, 
                max_iterations=self.settings.agent_max_iterations,
                return_intermediate_steps=True
            )

            # Pass dictionaries for context
            task_dicts = [{"description": t.description} for t in tasks]
            task_input = self.get_task_prompt(task_dicts, context)
            
            # Execute with retry logic for transient errors
            result = None
            last_error = None
            for attempt in range(self.MAX_RETRIES + 1):
                try:
                    result = agent_executor.invoke({"input": task_input})
                    break
                except Exception as invoke_err:
                    last_error = invoke_err
                    if attempt < self.MAX_RETRIES and self._is_retryable_error(invoke_err):
                        delay = self.RETRY_BASE_DELAY * (2 ** attempt)
                        logger.warning(
                            f"{self.agent_type.value} attempt {attempt + 1} failed with retryable error: {invoke_err}. "
                            f"Retrying in {delay}s..."
                        )
                        time.sleep(delay)
                    else:
                        raise
            
            final_output = result.get("output", "")
            intermediate_steps = result.get("intermediate_steps", [])
            
            # Track tool call durations by estimating from step timestamps
            step_start = time.time()
            for i, (action, observation) in enumerate(intermediate_steps):
                step_end = time.time()
                # For the first step, estimate duration; for subsequent steps,
                # the elapsed time between processing steps is a rough proxy
                estimated_duration = (step_end - step_start) / max(len(intermediate_steps), 1)
                tool_calls_record.append(ToolResult(
                    tool_name=action.tool,
                    input_args=action.tool_input if isinstance(action.tool_input, dict) else {"input": str(action.tool_input)},
                    output=str(observation)[:500] + ("..." if len(str(observation)) > 500 else ""),
                    success=True,
                    duration_seconds=round(estimated_duration, 3)
                ))
                reasoning_steps.append(f"Used tool {action.tool}")

            if "Agent stopped due to max iterations" in final_output:
                error_msg = f"Agent stopped due to max iterations ({self.settings.agent_max_iterations}). The LLM model may be stuck in a loop."
                logger.error(f"{self.agent_type.value} failed: {error_msg}")
                status = AgentStatus.FAILED
                parsed_findings = []
            else:
                logger.debug(f"[{self.agent_type.value}] RAW LLM OUTPUT:\n{final_output}")
                
                try:
                    logger.info(f"Extracting structured JSON from {self.agent_type.value} output...")
                    structured_llm = self.llm.with_structured_output(FindingsOutput)
                    extraction_prompt = ChatPromptTemplate.from_messages([
                        ("system", "Extract all findings from the provided text into the structured format. If no findings are present, return an empty list."),
                        ("human", "{text}")
                    ])
                    extractor = extraction_prompt | structured_llm
                    
                    extracted = extractor.invoke({"text": final_output})
                    
                    if extracted and extracted.findings:
                        for f in extracted.findings:
                            findings.append(f)
                    
                    status = AgentStatus.COMPLETED
                except Exception as e:
                    logger.error(f"Failed to extract structured JSON from {self.agent_type.value}. Error: {e}")
                    fallback = AgentFinding(
                        title="Agent Output (Extraction Error)",
                        description=final_output.strip() if final_output else "No output",
                        confidence=0.0,
                        category="Unparsed",
                        evidence=[]
                    )
                    findings.append(fallback)
                    status = AgentStatus.COMPLETED
            
            # Mark tasks completed
            completed_tasks = []
            for task in tasks:
                completed_tasks.append(InvestigationTask(
                    task_id=task.task_id,
                    agent_type=task.agent_type,
                    description=task.description,
                    status=status,
                    created_at=task.created_at,
                    completed_at=datetime.now(timezone.utc)
                ))
            tasks = completed_tasks

        except Exception as e:
            err_str = str(e).lower()
            if "connection" in err_str or "unreachable" in err_str or "failed to connect" in err_str:
                error_msg = f"Network Error: Unable to reach Ollama Cloud endpoint at {self.settings.ollama_base_url}. Details: {str(e)}"
            elif "timeout" in err_str:
                error_msg = f"Timeout Error: Ollama Cloud response took too long. Details: {str(e)}"
            elif "404" in err_str or "not found" in err_str:
                error_msg = f"Model or Endpoint Unavailable: Please check your Ollama Cloud endpoint and verify that the model '{self.settings.ollama_model}' is supported. Details: {str(e)}"
            else:
                error_msg = f"Agent Execution Error: {str(e)}"
            
            logger.error(f"{self.agent_type.value} failed: {error_msg}")
            logger.error(traceback.format_exc())
            status = AgentStatus.FAILED

        return AgentReport(
            agent_type=self.agent_type,
            status=status,
            tasks=tasks,
            findings=findings,
            tool_calls=tool_calls_record,
            reasoning_steps=reasoning_steps,
            started_at=started_at,
            completed_at=datetime.now(timezone.utc),
            error=error_msg
        )
