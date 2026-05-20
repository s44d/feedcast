import json
from typing import Annotated
from typing_extensions import TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langchain_ollama import ChatOllama
from langchain_core.messages import ToolMessage
from langchain_core.tools import tool
from fetch import fetch_all_feeds, load_feeds_config
from summarize import summarize
from tts import generate_podcast

class AgentState(TypedDict):
    messages: Annotated[list, add_messages]
    summaries: list[dict]
    articles: list[dict]
    total_articles: int

@tool
def fetch_feeds(max_per_feed: int = 3) -> str:
    """Fetch top articles from all configured RSS feeds."""
    articles = fetch_all_feeds(max_per_feed=max_per_feed)
    return json.dumps([{"title": a["title"], "text": a["text"], "feed": a["feed"]} for a in articles])

# Stub: dispatched manually in tool_node, not invoked via the @tool decorator path
@tool
def summarize_article() -> str:
    """Summarize the next fetched article."""
    ...

tools = [fetch_feeds, summarize_article]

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

        elif tool_call["name"] == "fetch_feeds":
            raw = fetch_feeds.invoke(tool_call["args"])
            new_articles = json.loads(raw)
            new_total = len(new_articles)
            titles = "\n".join(f"{i+1}. [{a['feed']}] {a['title']}" for i, a in enumerate(new_articles))
            print(f"\nSummarizing {new_total} articles...")
            for article in new_articles:
                s = summarize({"title": article["title"], "text": article["text"]})
                s["title"] = article["title"]
                new_summaries = new_summaries + [s]
                print(f"  [{len(new_summaries)}/{new_total}] {article['title'][:60]}")
            generate_podcast(new_summaries)
            result = (
                f"Fetched and summarized {new_total} articles from {len(set(a['feed'] for a in new_articles))} feeds:\n{titles}\n\n"
                f"All summaries collected and podcast generated."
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
    _config = load_feeds_config()
    _feed_names = ", ".join(f["name"] for f in _config["feeds"])
    _max_per = _config["max_articles_per_feed"]

    initial_state = {
        "messages": [
            ("system", f"""You are an agent that creates tech news podcasts.
Call fetch_feeds to fetch articles from: {_feed_names}.
Summarization and podcast generation happen automatically — you only need to call fetch_feeds once."""),
            ("user", f"Fetch up to {_max_per} articles per feed from: {_feed_names}, then generate a podcast.")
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
