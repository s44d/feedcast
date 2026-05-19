import json
from typing import Annotated
from typing_extensions import TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langchain_ollama import ChatOllama
from langchain_core.messages import ToolMessage
from langchain_core.tools import tool
from fetch import fetch_hn_articles
from summarize import summarize
from tts import generate_podcast

class AgentState(TypedDict):
    messages: Annotated[list, add_messages]
    summaries: list[dict]
    articles: list[dict]
    total_articles: int

@tool
def fetch_hn(max_articles: int = 3) -> str:
    """Fetch top articles from Hacker News."""
    articles = fetch_hn_articles(max_articles=max_articles)
    return json.dumps([{"title": a["title"], "text": a["text"]} for a in articles])

# Stub: dispatched manually in tool_node, not invoked via the @tool decorator path
@tool
def summarize_article() -> str:
    """Summarize the next fetched article."""
    ...

tools = [fetch_hn, summarize_article]

model = ChatOllama(model="qwen2.5:3b").bind_tools(tools)

def llm_node(state: AgentState) -> AgentState:
    response = model.invoke(state["messages"])
    return {"messages": [response]}

def tool_node(state: AgentState) -> AgentState:
    last_message = state["messages"][-1]
    new_summaries = state["summaries"]
    new_articles = state["articles"]
    new_total = state["total_articles"]
    tool_messages = []

    for tool_call in last_message.tool_calls:
        if tool_call["name"] == "create_podcast":
            generate_podcast(new_summaries)
            result = "Podcast generated with all summaries"

        elif tool_call["name"] == "summarize_article":
            article_index = len(new_summaries)
            article = new_articles[article_index]
            summary = summarize({"title": article["title"], "text": article["text"]})
            summary["title"] = article["title"]
            new_summaries = new_summaries + [summary]
            remaining = new_total - len(new_summaries)
            if remaining > 0:
                result = f"Summary done. {len(new_summaries)}/{new_total} summaries collected. Call summarize_article again for the next article."
            else:
                generate_podcast(new_summaries)
                result = f"All {new_total} summaries collected. Podcast generated."

        elif tool_call["name"] == "fetch_hn":
            raw = fetch_hn.invoke(tool_call["args"])
            new_articles = json.loads(raw)
            new_total = len(new_articles)
            titles = "\n".join(f"{i+1}. {a['title']}" for i, a in enumerate(new_articles))
            result = (
                f"Fetched {new_total} articles:\n{titles}\n\n"
                f"You MUST now call summarize_article exactly {new_total} times. "
                f"Do NOT call create_podcast until all {new_total} summaries are done."
            )

        else:
            result = f"Unknown tool: {tool_call['name']}"

        tool_messages.append(ToolMessage(content=str(result), tool_call_id=tool_call["id"]))

    return {
        "messages": tool_messages,
        "summaries": new_summaries,
        "articles": new_articles,
        "total_articles": new_total
    }

def should_continue(state: AgentState) -> str:
    """Decides whether it should stop or continue"""
    last_message = state["messages"][-1]
    if hasattr(last_message, "tool_calls") and last_message.tool_calls:
        return "execute_tool"
    return END

graph_builder = StateGraph(AgentState)

graph_builder.add_node("llm", llm_node)
graph_builder.add_node("tool", tool_node)

graph_builder.add_edge(START, "llm")
graph_builder.add_conditional_edges("llm", should_continue, {
    "execute_tool": "tool",
    END: END
})
graph_builder.add_edge("tool", "llm")

graph = graph_builder.compile()

if __name__ == "__main__":
    initial_state = {
        "messages": [
            ("system", """You are an agent that creates tech news podcasts.
Fetch articles, then call summarize_article once for each article.
The podcast is generated automatically after all articles are summarized."""),
            ("user", "Fetch 3 articles from Hacker News, summarize them, and generate a podcast.")
        ],
        "summaries": [],
        "articles": [],
        "total_articles": 0
    }

    print("Launch LangGraph agent...\n")
    for event in graph.stream(initial_state):
        for node_name, node_output in event.items():
            print(f"[{node_name}]")
            if "summaries" in node_output and node_output["summaries"]:
                print(f"  Summaries collected: {len(node_output['summaries'])}")
            if "messages" in node_output:
                last = node_output["messages"][-1]
                if hasattr(last, "tool_calls") and last.tool_calls:
                    print(f"  Tool called: {last.tool_calls[0]['name']}")
                elif hasattr(last, "content") and last.content:
                    print(f"  Message: {last.content[:100]}")
