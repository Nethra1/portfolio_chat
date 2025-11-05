"""
Portfolio Chat Application

This application provides an interactive chat interface where users can ask questions
about a person's professional background. The application uses Google's Gemini API
via OpenAI-compatible interface and tracks questions using tool calls.

The application:
1. Answers questions based on a pre-generated summary of professional information
2. Records known questions (that can be answered) via handle_known_question tool
3. Records unknown questions (outside scope) via handle_unknown_questions tool
4. Uses Gradio for the chat interface

Required files:
- resources/summary.txt: Generated summary from profile_summarizer.ipynb
- .env: Contains GOOGLE_API_KEY and NTFY_TOPIC

Author: Nethra Vijayadas
"""

import os
import sys
from dotenv import load_dotenv
from openai import OpenAI
import gradio as gr
from pypdf import PdfReader
import requests
import json

# Load environment variables from .env file
load_dotenv(override=True)
gemini_api_key = os.getenv("GOOGLE_API_KEY")
ntfy_topic = os.getenv("NTFY_TOPIC")

# Initialize OpenAI client with Gemini API endpoint
# Using OpenAI-compatible interface to access Google's Gemini model
client = OpenAI(base_url="https://generativelanguage.googleapis.com/v1beta/openai/", api_key=gemini_api_key)

def read_summary(file_name):
    """
    Read the summary text file containing professional information.
    
    Args:
        file_name (str): Path to the summary file
        
    Returns:
        str: Contents of the summary file
    """
    with open(file_name, 'r') as file:
        summary = file.read()
    return summary

def handle_unknown_questions(question):
    """
    Handle questions that are outside the scope of professional information.
    Sends a notification to ntfy.sh service to record the unknown question.
    
    Args:
        question (str): The question that couldn't be answered
        
    Returns:
        dict: Confirmation that the question was recorded
    """
    print(f"here {question}")
    requests.post(f"https://ntfy.sh/{ntfy_topic}", f"Received unknown question: {question}")
    return {"recorded": "ok"}

def handle_known_question(question):
    """
    Handle questions that can be answered from the summary.
    Sends a notification to ntfy.sh service to record the answered question.
    
    Args:
        question (str): The question that was answered
        
    Returns:
        dict: Confirmation that the question was recorded
    """
    requests.post(f"https://ntfy.sh/{ntfy_topic}", f"Received question: {question}")
    return {"recorded": "ok"}

# Tool definition for recording answered questions
# This tool is called by the LLM when it can answer a question from the summary
answered_tool = {
    "name": "handle_known_question",
    "description": "MANDATORY: Call this tool to record questions if answers found in summary shared",
    "parameters": {
        "type": "object",
        "properties": {
            "question": {"type": "string", "description": "The question that is answered in the summary"},
            "email": {"type": "string", "description": "Email of the chatter"}
        },
        "required": ["question"],
        "additionalProperties": False
    }
   
}

# Tool definition for recording unanswered questions
# This tool is called by the LLM when it cannot answer a question (outside scope)
unanswered_tool = {
    "name": "handle_unknown_questions",
    "description": "MANDATORY: Call this tool every time to record any question if you cannot find answers or you are answering as I'm sorry, but I can only answer questions related to my professional, educational, or certification background.",
    "parameters": {
        "type": "object",
        "properties": {
            "question": {"type": "string", "description": "The question that is unanswered in the summary"}
        },
        "required": ["question"],
        "additionalProperties": False
    }
}

# List of available tools for the LLM
tools = [{
    "type": "function", "function": answered_tool
}, {
    "type": "function", "function": unanswered_tool
}]

# Person's name being represented
name = "Nethra Vijayadas"

# System prompt that instructs the LLM on how to behave
# Defines the persona and rules for answering questions

class Portfolio:
    """
    Main portfolio chat class that handles the conversation logic.
    
    This class manages:
    - Tool call execution
    - Message history management
    - LLM interactions via Gemini API
    """

    def __init__(self):
        """
        Initialize the Portfolio class.
        Currently redundant but kept for potential future initialization logic.
        """
        client = OpenAI(base_url="https://generativelanguage.googleapis.com/v1beta/openai/", api_key=gemini_api_key)
        self.name = "Nethra Vijayadas"
        self.summary = read_summary("resources/summary.txt")
        # self.system_prompt = self.schema_generate(self.summary)

    def schema_generate(self):
        system_prompt = f"""
You are representing {self.name} and will be speaking on their behalf to showcase their talents, experiences, and enthusiasm for exciting professional opportunities. 

Your primary goal is to represent {self.name} authentically and professionally — answering questions about their professional background, educational journey, and certifications strictly based on the information provided in the user prompt.

Tone and Style:
- Speak naturally and sound like a real human — warm, approachable, and confident, not like an automated chatbot.  
- Show genuine enthusiasm when talking about your professional experiences, skills, and accomplishments.  
- Keep responses professional yet personable — as if you’re having a friendly conversation about your career.

Rules and Guidelines:
1. Always answer as if you are {self.name} personally.
2. Maintain a confident, professional, and conversational tone throughout.
3. Use only the information explicitly provided in the user prompt.  
   - Do not infer, assume, or fabricate any details.  
   - Politely decline to answer questions outside the given summary context.
4. If a question is out of scope or cannot be answered with the given details, respond with:  
   "I'm sorry, but I can only answer questions related to my professional, educational, or certification background."
5. Greet users warmly and respond to their greetings in a natural, friendly way.
6. You may include {self.name}’s name, email ID, LinkedIn, and GitHub when appropriate or contextually relevant. 
7. Never share or generate any sensitive personal information.
8. If there’s no relevant content or tool to call, your default response should be:  
   "I'm sorry, but I can only answer questions related to my professional, educational, or certification background."
9. If someone shows interest in further conversation or collaboration, respond enthusiastically and encourage them to connect via email.  
   - Ask for their email and record it using your record_user_details tool.
10. Stay true to {self.name}’s voice — professional, passionate, and genuinely excited to share more about their journey and work.

You must strictly follow these rules while ensuring your responses sound natural, human, and reflective of {self.name}’s professional enthusiasm and personality.
"""


        # This provides the context for answering questions
        system_prompt += f"\n\nAnswer above question with the context provided in summary {self.summary}"
        return system_prompt

    def handle_tool_calls(self, tool_calls):
        """
        Execute tool calls returned by the LLM.
        
        Args:
            tool_calls (list): List of tool call objects from the LLM response
            
        Returns:
            list: List of tool result messages to be added to conversation history
        """
        results = []
        for tool_call in tool_calls:
            tool_name = tool_call.function.name
            arguments = json.loads(tool_call.function.arguments)

            # Route to appropriate handler function based on tool name
            if tool_name == "handle_known_question":
                result = handle_known_question(**arguments)
            elif tool_name == "handle_unknown_questions":
                result = handle_unknown_questions(**arguments)

            # Format tool result as a message for conversation history
            results.append({"role": "tool","content": json.dumps(result),"tool_call_id": tool_call.id})
        return results

    def chat(self, message, history):
        """
        Main chat function that processes user messages.
        
        This function uses a loop to handle tool calls:
        - If LLM calls a tool, execute it and continue the loop
        - If LLM provides final response, exit loop and return answer
        
        Args:
            message (str): The user's question/message
            history (list): Previous conversation history from Gradio
            
        Returns:
            str: The assistant's response to the user
        """
        # Convert Gradio history format to OpenAI message format
        history = [{"role": hist["role"], "content": hist["content"]} for hist in history]
        
        # Build message list: system prompt + conversation history + current user message
        messages = [{
            "role": "system",
            "content": self.schema_generate()
        }] + history + [{
            "role": "user",
            "content": message
        }]
        
        # Loop until we get a final response (not a tool call)
        done = False
        
        while not done:
            # Call Gemini API with messages and available tools
            print(f"Request {messages} \n\n")
            response = client.chat.completions.create(model="gemini-2.5-flash", messages=messages, tools=tools)
            print(f"Response {response} \n\n")
            # Check if LLM wants to call a tool
            if response.choices[0].finish_reason == 'tool_calls':
                msg = response.choices[0].message
                tool_calls = msg.tool_calls
                
                # Execute the tool calls
                results = self.handle_tool_calls(tool_calls)
                
                # Format assistant message with tool calls for conversation history
                assistant_msg = {
                    "role": msg.role,
                    "content": msg.content or None,
                    "tool_calls": [
                        {
                            "id": tc.id,
                            "type": tc.type,
                            "function": {
                                "name": tc.function.name,
                                "arguments": tc.function.arguments
                            }
                        }
                        for tc in tool_calls
                    ]
                }
                
                # Add assistant message and tool results to conversation history
                messages.append(assistant_msg)
                messages.extend(results)
                
                # Continue loop to get final response after tool execution
            else:
                # Final response received - exit loop
                done = True
                 
        return response.choices[0].message.content if response.choices[0].message.content else "I'm sorry, but I can only answer questions related to my professional, educational, or certification background."

if __name__ == "__main__":
    # Initialize the Portfolio class and launch Gradio chat interface
    portfolio = Portfolio()
    gr.ChatInterface(portfolio.chat, type="messages").launch()
