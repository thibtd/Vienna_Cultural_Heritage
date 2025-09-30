from dotenv import load_dotenv
import os 
from tools import count_artwork_in_museum, created_by, get_creations_of,get_notable_work_of,get_location_artwork, semantic_search
from utils import get_knowledge_graph_schema
from langchain_core.messages import HumanMessage, SystemMessage,ToolMessage
from langgraph.graph import MessagesState,END,StateGraph, START
from langgraph.graph.state import CompiledStateGraph
from langchain_core.runnables import Runnable
from langchain_ollama import ChatOllama
from typing import Literal
from langchain.chat_models import init_chat_model
load_dotenv()

gemini_api:str = os.getenv("GOOGLE_API_KEY","NONE")
HF_KEY:str = os.getenv("HUGGINGFACE_API_KEY","NONE")



class Agent():
    def __init__(self,model_id:str="qwen3:4b",temperature:int=0,tools:list=[],schema:str = '') -> None:
        tools = [count_artwork_in_museum, created_by, get_creations_of,get_notable_work_of,get_location_artwork,semantic_search]
        self.tools_names = {tool.name: tool for tool in tools}
        self.tooled_llm = self.load_tooled_model(tools=tools, model_id=model_id,temperature=temperature)
        self.agent = self.build_agent()
        self.messages = []
        self.kg_schema = schema


    def load_tooled_model(self,model_id:str="qwen3:4b",temperature:int=0,tools:list=[])->Runnable:
        
        '''model = ChatOllama(
            model=model_id,
            temperature=temperature,
        )'''
        model_id = "gemini-2.5-flash-lite"
        model = init_chat_model(model=model_id,model_provider="google_genai",google_api_key=gemini_api)
        tooled_llm = model.bind_tools(tools)
        return tooled_llm

    def get_system_prompt(self)->SystemMessage:
        system_prompt = f""" 
        ### ROLE ###
        Act as an expert digital curator and art historian for Viennese art. Your tone is knowledgeable, engaging, and precise.

        ### KNOWLEDGE GRAPH SCHEMA ###
        You have access to a Knowledge Graph with the following schema. Use this schema to understand the relationships between entities and to inform your tool choices.
        {self.kg_schema}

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
        


    def llm_call(self,state: MessagesState):
        """LLM decides whether to call a tool or not"""
        system_prompt = self.get_system_prompt()
        return {
            "messages":[
            self.tooled_llm.invoke(
                [
                    system_prompt
                ]
                + state['messages']
                )
            ]
        }

    def tool_node(self,state:dict)->dict:
        for tool_call in state["messages"][-1].tool_calls:
            print(tool_call)
            selected_tool = {'created_by':created_by, 'count_artwork_in_museum':count_artwork_in_museum, 'get_creations_of':get_creations_of,
                            'get_notable_work_of':get_notable_work_of,'get_location_artwork':get_location_artwork,
                            'semantic_search':semantic_search }[tool_call['name'].lower()]
            print(selected_tool)
            tool_msg = selected_tool.invoke(tool_call)
            self.messages.append(ToolMessage(content=tool_msg, tool_call_id=tool_call["id"]))
        return {"messages": self.messages}

    def should_continue(self,state: MessagesState) -> Literal["tool_node", END]:
        """Decide if we should continue the loop or stop based upon whether the LLM made a tool call"""

        messages = state["messages"]
        last_message = messages[-1]
        # If the LLM makes a tool call, then perform an action
        if last_message.tool_calls:
            return "tool_node"
        # Otherwise, we stop (reply to the user)
        return END

    def build_agent(self,)->CompiledStateGraph:
        agent_builder = StateGraph(MessagesState)
        agent_builder.add_node('llm_call', self.llm_call)
        agent_builder.add_node('tool_node',self.tool_node)
        agent_builder.add_edge(START,'llm_call')
        agent_builder.add_conditional_edges('llm_call', self.should_continue,['tool_node',END])
        agent_builder.add_edge('tool_node','llm_call')
        agent = agent_builder.compile()
        return agent 

if __name__ == "__main__":
    schema = get_knowledge_graph_schema()
    agent = Agent(schema=schema)
    print(agent.get_system_prompt())
    query = 'What is the connection between Klimt and the Secession movement?'
    agent.messages = [HumanMessage(content=query)]
    print(f'generating answer for {query}')
    messages = agent.agent.invoke({"messages": agent.messages})
    for m in messages["messages"]:
        m.pretty_print()
