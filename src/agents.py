from functools import lru_cache

from langchain.agents import AgentExecutor, create_openai_tools_agent
from langchain_core.messages import HumanMessage
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_openai import ChatOpenAI

from src.config import settings
from src.guardrails import ContentValidator
from src.routing import latest_draft
from src.tools import image_prompt_generator, search_tool, seo_analyzer, web_scraper


@lru_cache(maxsize=1)
def get_llm() -> ChatOpenAI:
    """Create the chat model on first use, so importing this module needs no key."""
    key = settings.openai_api_key.get_secret_value()
    if not key:
        raise RuntimeError("OPENAI_API_KEY is not set. Copy .env.example to .env and add your key.")
    return ChatOpenAI(model=settings.model_name, api_key=key)


def create_agent(llm, tools, system_prompt):
    """Helper function to create an agent with tools."""
    prompt = ChatPromptTemplate.from_messages(
        [
            ("system", system_prompt),
            MessagesPlaceholder(variable_name="messages"),
            MessagesPlaceholder(variable_name="agent_scratchpad"),
        ]
    )
    agent = create_openai_tools_agent(llm, tools, prompt)
    return AgentExecutor(agent=agent, tools=tools)


def agent_node(state, agent, name):
    result = agent.invoke({"messages": state["messages"]})
    return {"messages": [HumanMessage(content=result["output"], name=name)]}


# --- Agent Prompts ---

researcher_prompt = (
    "You are a Senior Market Researcher. Your goal is to uncover deep insights, statistics, and trends. "
    "1. Use 'duckduckgo_search' to find relevant articles and sources. "
    "2. Use 'web_scraper' to read the full content of promising search results to get specific details. "
    "3. Compile a comprehensive report citing your sources. Be factual and detailed."
)

content_prompt = (
    "You are a Content Strategist. Your goal is to craft compelling marketing narratives. "
    "Based on the research provided, draft high-quality content in Markdown. "
    "It MUST have '## Introduction' and '## Conclusion' headings and at least 300 words. "
    "If the Compliance Officer listed issues, fix every one of them and return the full revised piece. "
    "Tailor the tone to the audience (Professional yet engaging)."
)

seo_prompt = (
    "You are an SEO Optimizer. Your goal is to ensure content ranks high on search engines. "
    "1. Analyze the draft content using 'seo_analyzer' against relevant keywords. "
    "2. Improve headings, keyword use and structure without hurting readability. "
    "3. Return the FULL improved article (keep the '## Introduction' and '## Conclusion' headings), "
    "followed by a short list of the changes you made."
)

visual_prompt = (
    "You are a Visual Designer. Your goal is to conceptualize imagery that complements the text. "
    "1. Read the content draft. "
    "2. Use 'image_prompt_generator' to create 3 distinct image prompts that could be used as headers or social media graphics. "
    "3. Describe why each prompt fits the content."
)


@lru_cache(maxsize=None)
def _agent(kind: str):
    llm = get_llm()
    if kind == "research":
        return create_agent(llm, [search_tool, web_scraper], researcher_prompt)
    if kind == "content":
        return create_agent(llm, [], content_prompt)
    if kind == "seo":
        return create_agent(llm, [seo_analyzer], seo_prompt)
    if kind == "visual":
        return create_agent(llm, [image_prompt_generator], visual_prompt)
    raise ValueError(kind)


# --- Node Functions ---

def research_node(state):
    return agent_node(state, _agent("research"), "Senior_Researcher")


def content_node(state):
    return agent_node(state, _agent("content"), "Content_Strategist")


def seo_node(state):
    return agent_node(state, _agent("seo"), "SEO_Optimizer")


def visual_node(state):
    return agent_node(state, _agent("visual"), "Visual_Designer")


def compliance_node(state):
    """Run the guardrails directly on the latest draft (no LLM, same result every time)."""
    draft = latest_draft(state["messages"])
    result = ContentValidator.validate(draft)
    return {"messages": [HumanMessage(content=result["feedback"], name="Compliance_Officer")]}
