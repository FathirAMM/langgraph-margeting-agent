import sqlite3

from langchain_core.output_parsers.openai_functions import JsonOutputFunctionsParser
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langgraph.graph import END, StateGraph

from src.agents import compliance_node, content_node, get_llm, research_node, seo_node, visual_node
from src.config import settings
from src.routing import MEMBERS as members
from src.routing import OPTIONS as options
from src.routing import safe_route
from src.state import AgentState

# --- Supervisor Logic ---
system_prompt = (
    "You are the Lead Editor (Supervisor) of a marketing agency. "
    "Your team consists of: {members}. "
    "Your role is to orchestrate the workflow to produce high-quality marketing assets.\n\n"
    "Standard Workflow Guide:\n"
    "1. Start with 'Senior_Researcher' to gather information.\n"
    "2. Pass to 'Content_Strategist' to draft the content.\n"
    "3. Pass to 'SEO_Optimizer' to refine the draft.\n"
    "4. Pass to 'Visual_Designer' to create image assets.\n"
    "5. Pass to 'Compliance_Officer' to check against guardrails.\n"
    "6. If Compliance rejects, send back to 'Content_Strategist' for revisions.\n"
    "7. If Compliance approves, FINISH.\n\n"
    "Given the conversation history, who should act next?"
)

function_def = {
    "name": "route",
    "description": "Select the next role.",
    "parameters": {
        "title": "routeSchema",
        "type": "object",
        "properties": {"next": {"title": "Next", "anyOf": [{"enum": options}]}},
        "required": ["next"],
    },
}

prompt = ChatPromptTemplate.from_messages(
    [
        ("system", system_prompt),
        MessagesPlaceholder(variable_name="messages"),
        (
            "system",
            "Given the conversation above, who should act next? "
            "Or should we FINISH? Select one of: {options}",
        ),
    ]
).partial(options=str(options), members=", ".join(members))

_supervisor_chain = None


def supervisor_node(state):
    """Ask the LLM who goes next, then apply the safety rules in src/routing.py."""
    global _supervisor_chain
    if _supervisor_chain is None:
        _supervisor_chain = (
            prompt
            | get_llm().bind_functions(functions=[function_def], function_call="route")
            | JsonOutputFunctionsParser()
        )
    proposed = _supervisor_chain.invoke({"messages": state["messages"]}).get("next")
    return {"next": safe_route(proposed, state["messages"], settings.max_revisions)}


# --- Graph Construction ---
workflow = StateGraph(AgentState)

workflow.add_node("Supervisor", supervisor_node)
workflow.add_node("Senior_Researcher", research_node)
workflow.add_node("Content_Strategist", content_node)
workflow.add_node("SEO_Optimizer", seo_node)
workflow.add_node("Visual_Designer", visual_node)
workflow.add_node("Compliance_Officer", compliance_node)

for member in members:
    workflow.add_edge(member, "Supervisor")

workflow.add_conditional_edges(
    "Supervisor",
    lambda x: x["next"],
    {**{m: m for m in members}, "FINISH": END},
)

workflow.set_entry_point("Supervisor")


def build_graph(checkpointer=None):
    """Compile the graph. By default threads are saved in a local SQLite file."""
    if checkpointer is None:
        from langgraph.checkpoint.sqlite import SqliteSaver

        conn = sqlite3.connect(settings.checkpoint_db, check_same_thread=False)
        checkpointer = SqliteSaver(conn)
    return workflow.compile(checkpointer=checkpointer)
