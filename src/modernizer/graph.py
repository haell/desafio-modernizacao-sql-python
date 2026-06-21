"""Definicao do grafo LangGraph da pipeline de modernizacao."""

from langgraph.graph import END, START, StateGraph

from modernizer.nodes.generation import generate_code_node
from modernizer.nodes.parsing import parse_procedure_node
from modernizer.nodes.semantic_analysis import analyze_semantics_node
from modernizer.nodes.validation import validate_code_node
from modernizer.state import PipelineState


def build_graph():
    """Monta o fluxo principal da pipeline de modernizacao."""

    workflow = StateGraph(PipelineState)

    # Cada no representa uma etapa obrigatoria do desafio tecnico.
    workflow.add_node("parsing", parse_procedure_node)
    workflow.add_node("semantic_analysis", analyze_semantics_node)
    workflow.add_node("generation", generate_code_node)
    workflow.add_node("validation", validate_code_node)

    # As arestas definem a ordem de execucao das etapas.
    workflow.add_edge(START, "parsing")
    workflow.add_edge("parsing", "semantic_analysis")
    workflow.add_edge("semantic_analysis", "generation")
    workflow.add_edge("generation", "validation")
    workflow.add_edge("validation", END)

    return workflow.compile()


graph = build_graph()
