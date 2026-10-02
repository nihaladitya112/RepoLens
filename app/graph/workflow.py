from langgraph.graph import StateGraph, START, END
from langchain_core.language_models.chat_models import BaseChatModel

from app.graph.state import InvestigationState
from app.graph.nodes import WorkflowNodes
from app.config.settings import Settings

def build_investigation_workflow(llm: BaseChatModel, settings: Settings):
    nodes = WorkflowNodes(llm, settings)
    
    workflow = StateGraph(InvestigationState)
    
    # Add nodes
    workflow.add_node("supervisor_node", nodes.supervisor_node)
    workflow.add_node("architecture_node", nodes.architecture_node)
    workflow.add_node("execution_flow_node", nodes.execution_flow_node)
    workflow.add_node("api_data_node", nodes.api_data_node)
    workflow.add_node("setup_node", nodes.setup_node)
    workflow.add_node("merge_results_node", nodes.merge_results_node)
    
    # Phase 3 nodes
    workflow.add_node("reviewer_node", nodes.reviewer_node)
    workflow.add_node("revision_node", nodes.revision_node)
    workflow.add_node("synthesizer_node", nodes.synthesizer_node)
    
    # Add edges
    workflow.add_edge(START, "supervisor_node")
    
    if settings.parallel_execution:
        # Fan out
        workflow.add_edge("supervisor_node", "architecture_node")
        workflow.add_edge("supervisor_node", "execution_flow_node")
        workflow.add_edge("supervisor_node", "api_data_node")
        workflow.add_edge("supervisor_node", "setup_node")
        
        # Fan in
        workflow.add_edge("architecture_node", "merge_results_node")
        workflow.add_edge("execution_flow_node", "merge_results_node")
        workflow.add_edge("api_data_node", "merge_results_node")
        workflow.add_edge("setup_node", "merge_results_node")
    else:
        # Sequential execution for easier debugging and cleaner timeline
        workflow.add_edge("supervisor_node", "architecture_node")
        workflow.add_edge("architecture_node", "execution_flow_node")
        workflow.add_edge("execution_flow_node", "api_data_node")
        workflow.add_edge("api_data_node", "setup_node")
        workflow.add_edge("setup_node", "merge_results_node")
        
    # Phase 3 edges
    workflow.add_edge("merge_results_node", "reviewer_node")
    
    def _should_revise(state: InvestigationState) -> str:
        # Skip revision loop — small models (7B) rarely improve on re-investigation
        # and it adds 3-5 minutes of wasted LLM calls with marginal quality gain.
        return "synthesizer_node"
        
    workflow.add_conditional_edges(
        "reviewer_node",
        _should_revise,
        {"revision_node": "revision_node", "synthesizer_node": "synthesizer_node"}
    )
    workflow.add_edge("revision_node", "synthesizer_node")
    workflow.add_edge("synthesizer_node", END)
    
    return workflow.compile()
