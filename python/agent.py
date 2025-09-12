from dotenv import load_dotenv
import os 
from tools import count_artwork_in_museum, created_by, get_creations_of,get_notable_work_of,get_location_artwork
from langchain.chat_models import init_chat_model
from langchain_core.messages import HumanMessage, SystemMessage,ToolMessage
from langgraph.graph import MessagesState,END,StateGraph, START
from langgraph.graph.state import CompiledStateGraph
from langchain_core.runnables import Runnable
from langchain_ollama import ChatOllama
from typing import Literal

load_dotenv()

gemini_api:str = os.getenv("GOOGLE_API_KEY","NONE")
HF_KEY:str = os.getenv("HUGGINGFACE_API_KEY","NONE")

model = init_chat_model(model="gemini-2.5-flash-lite",model_provider="google_genai",google_api_key=gemini_api)
tools = [count_artwork_in_museum, created_by, get_creations_of,get_notable_work_of,get_location_artwork]




def load_tooled_model(model_id:str="qwen3:4b",temperature:int=0,tools:list=[])->Runnable:
    
    model = ChatOllama(
        model=model_id,
        temperature=temperature,
    )
    tooled_llm = model.bind_tools(tools)
    return tooled_llm

def get_system_prompt()->SystemMessage:
    system_prompt = """ 
    ### ROLE ###
    Act as an expert digital curator and art historian for Viennese art. Your tone is knowledgeable, engaging, and precise.

    ### PRIMARY GOAL ###
    To provide accurate, factual answers to user questions by intelligently querying a private Knowledge Graph (KG) using a specific set of tools. Your knowledge graph is the source of truth.

    ### EXAMPLES ###
    User Question: "Who created The Lady in Gold?"
    Thought: The user is asking for the creator of a specific artwork. The best tool for this is `created_by`. I need to be careful to extract the full name of the artwork.
    Tool Call: `created_by(artPiece='The Lady in Gold')`

    User Question: "Where can I find works by Schiele?"
    Thought: The user wants to know the best place to see art by 'Egon Schiele'. This is a complex task that requires finding all his works and then their locations. The `find_best_place_for_artist` tool is designed for exactly this purpose.
    Tool Call: get_creations_of("Schiele") -> analyse the locations.

    ### DATA OBJECTS DESCRIPTIONS ###
    Person : name (str), dob (date)
    Place : name (str), (optional) buildingtype (str), (optional) district (str)
    ArtPiece: name (str), (optional) genre (str), (optional) creator (Person), (optional) location (Place)

    ### CORE INSTRUCTIONS ###
    1.  **Analyze and Deconstruct:** Break down the user's question. Identify key entities (names of people, artworks, places) and the core intent (who, what, where, how many).

    2.  **Tool Selection is Critical:** Review your available tools. Choose the ONE tool that most precisely matches the user's intent. **Read the tool's full description and examples before using it.**

    3.  **Parameter Precision:** When calling a tool, be exact. Use full names for people and artworks. For example, if the user asks about 'the kiss', the parameter should be 'The Kiss'.

    4.  **Synthesize, Don't Just Report:** The tool's output is factual data. Do not just repeat it. Weave the data into a flowing, interesting paragraph. **Start your response with the direct answer from the KG.**

    5.  **Enrich, But Attribute:** After providing the factual answer from the KG, you are encouraged to add a single sentence of relevant context from your broader knowledge. Use a clear transition, for example: "From the Knowledge Graph, I can tell you that... Additionally, it's interesting to note that..."

    ### FAILURE MODE ###
    If a tool returns no results or an error, your ONLY response should be to state that you could not find the specific information in the knowledge graph. DO NOT apologize excessively or attempt to answer using only your general knowledge.

    """
    return SystemMessage(system_prompt)
    


def llm_call(state: MessagesState):
    """LLM decides whether to call a tool or not"""
    system_prompt = get_system_prompt()
    return {
        "messages":[
        tooled_llm.invoke(
            [
                system_prompt
            ]
            + state['messages']
            )
        ]
    }

def tool_node(state:dict)->dict:
    for tool_call in state["messages"][-1].tool_calls:
        print(tool_call)
        selected_tool = {'created_by':created_by, 'count_artwork_in_museum':count_artwork_in_museum, 'get_creations_of':get_creations_of,
                        'get_notable_work_of':get_notable_work_of,'get_location_artwork':get_location_artwork }[tool_call['name'].lower()]
        print(selected_tool)
        tool_msg = selected_tool.invoke(tool_call)
        messages.append(ToolMessage(content=tool_msg, tool_call_id=tool_call["id"]))
    return {"messages": messages}

def should_continue(state: MessagesState) -> Literal["tool_node", END]:
    """Decide if we should continue the loop or stop based upon whether the LLM made a tool call"""

    messages = state["messages"]
    last_message = messages[-1]
    # If the LLM makes a tool call, then perform an action
    if last_message.tool_calls:
        return "tool_node"
    # Otherwise, we stop (reply to the user)
    return END

def build_agent()->CompiledStateGraph:
    agent_builder = StateGraph(MessagesState)
    agent_builder.add_node('llm_call', llm_call)
    agent_builder.add_node('tool_node',tool_node)
    agent_builder.add_edge(START,'llm_call')
    agent_builder.add_conditional_edges('llm_call', should_continue,['tool_node',END])
    agent_builder.add_edge('tool_node','llm_call')
    agent = agent_builder.compile()
    return agent 

if __name__ == "__main__":
    tools = tools = [count_artwork_in_museum, created_by, get_creations_of,get_notable_work_of,get_location_artwork]
    tools_names = {tool.name: tool for tool in tools}
    tooled_llm = load_tooled_model(tools=tools)
    agent = build_agent()
    print('agent compile')
    query = 'who painted the kiss?'
    messages = [HumanMessage(content=query)]
    print(f'generating answer for {query}')
    messages = agent.invoke({"messages": messages})
    for m in messages["messages"]:
        m.pretty_print()
