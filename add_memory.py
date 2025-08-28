import os
from dotenv import load_dotenv
from langchain.chat_models import init_chat_model
load_dotenv()

os.environ["OPENAI_API_KEY"] = os.getenv("OPENAI_API_KEY")
os.environ["TAVILY_API_KEY"] = os.getenv("TAVILY_API_KEY")

llm = init_chat_model("gpt-4.1")

from typing import Annotated


from langchain_tavily import TavilySearch
from langchain_core.messages import BaseMessage
from typing_extensions import TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import StateGraph
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode, tools_condition

class State(TypedDict):
    messages: Annotated[list, add_messages]

graph_builder = StateGraph(State)

tool = TavilySearch(max_results=2)
tools = [tool]
llm_with_tools = llm.bind_tools(tools)

def chatbot(state: State):
    return {"messages": [llm_with_tools.invoke(state["messages"])]}

graph_builder.add_node("chatbot", chatbot)

tool_node = ToolNode(tools=[tool])
graph_builder.add_node("tools", tool_node)

graph_builder.add_conditional_edges(
    "chatbot",
    tools_condition,
)
graph_builder.add_edge("tools", "chatbot")
graph_builder.set_entry_point("chatbot")

memory = InMemorySaver() # Chỉ lưu vào RAM, nếu muốn lưu vĩnh viễn dùng SqliteSaver or PostgresSaver and connect a database.
graph = graph_builder.compile(checkpointer=memory)

#3. Interact with your chatbot
# Tin nhắn đầu tiên
config = {"configurable": {"thread_id": "1"}}
events = graph.stream(
    {"messages": [{"role": "user", "content": "Tên tôi là Bộ"}]},
    config,
    stream_mode="values",
)
for event in events:
    event["messages"][-1].pretty_print()

# Tin nhắn thứ hai (sẽ nhớ tin nhắn trước)
events = graph.stream(
    {"messages": [{"role": "user", "content": "Tên tôi là gì?"}]},
    config,
    stream_mode="values",
)
for event in events:
    event["messages"][-1].pretty_print()