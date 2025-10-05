import streamlit as st
from transformers import pipeline, AutoModelForCausalLM, AutoTokenizer

# Set up the app
st.title("🤖 Hugging Face Chatbot")
st.write("Chat with an AI powered by Hugging Face transformers!")

# Initialize the chat history
if "messages" not in st.session_state:
    st.session_state.messages = []

# Display chat messages from history
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# Initialize the model (you can change this to any model you prefer)
@st.cache_resource
def load_model():
    model_name = "microsoft/DialoGPT-medium"  # Try others like "facebook/blenderbot-400M-distill"
    tokenizer = AutoTokenizer.from_pretrained(model_name)
    model = AutoModelForCausalLM.from_pretrained(model_name)
    return pipeline("text-generation", model=model, tokenizer=tokenizer)

chatbot = load_model()

# Chat input
if prompt := st.chat_input("What would you like to talk about?"):
    # Add user message to chat history
    st.session_state.messages.append({"role": "user", "content": prompt})
    # Display user message in chat message container
    with st.chat_message("user"):
        st.markdown(prompt)
    
    # Generate AI response
    with st.chat_message("assistant"):
        message_placeholder = st.empty()
        full_response = ""
        
        # Generate response
        chat_history = "\n".join([f"{msg['role']}: {msg['content']}" for msg in st.session_state.messages])
        inputs = f"{chat_history}\nassistant:"
        
        response = chatbot(
            inputs,
            max_length=1000,
            do_sample=True,
            top_p=0.95,
            top_k=50,
            temperature=0.7,
            num_return_sequences=1
        )
        
        full_response = response[0]['generated_text'].split("assistant:")[-1].strip()
        
        message_placeholder.markdown(full_response)
    
    # Add assistant response to chat history
    st.session_state.messages.append({"role": "assistant", "content": full_response})