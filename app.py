import streamlit as st 
from python.agent import Agent
from python.tools import count_artwork_in_museum, created_by, get_creations_of,get_notable_work_of,get_location_artwork
from langchain_core.messages import HumanMessage

st.title("ViennArt chatbot")
st.subheader("Ask me question about art in Vienna.")


agent = Agent()
    

def generate_agent_response(query:str):
    agent.messages = [HumanMessage(content=query)]
    messages = agent.agent.invoke({"messages": agent.messages})
    yield messages

# Initialize chat history
if "st_msg" not in st.session_state:
    st.session_state.st_msg = []


for message in st.session_state.st_msg:
    with st.chat_message(message['role']):
        st.markdown(message["content"])

if prompt := st.chat_input("What is up?"):
    # Add user message to chat history
    st.session_state.st_msg.append({"role": "user", "content": prompt})
    # Display user message in chat message container
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        stream = generate_agent_response(st.session_state.st_msg[-1]['content'])
        print('stream:')
        print(stream['messages'])

        response = st.write_stream(stream['messages'])
        st.session_state.st_msg.append({"role": "assistant", "content": response})




