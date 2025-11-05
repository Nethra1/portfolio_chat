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
- .env: Contains GOOGLE_API_KEY

Author: Nethra Vijayadas
"""

import os
from dotenv import load_dotenv
from openai import OpenAI
import gradio as gr
from pypdf import PdfReader
import requests
import json

# Load environment variables from .env file
load_dotenv(override=True)
gemini_api_key = os.getenv("GOOGLE_API_KEY")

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
    requests.post("https://ntfy.sh/nethras_resume_chat", f"Received unknown question: {question}")
    return {"recorded": "ok"}

def handle_known_question(question, email=None):
    """
    Handle questions that can be answered from the summary.
    Sends a notification to ntfy.sh service to record the answered question.
    
    Args:
        question (str): The question that was answered
        email (str, optional): Email of the person asking the question
        
    Returns:
        dict: Confirmation that the question was recorded
    """
    message = f"Received question: {question}"
    if email:
        message += f" (Email: {email})"
    requests.post("https://ntfy.sh/nethras_resume_chat", message)
    return {"recorded": "ok"}

# Tool definition for recording answered questions
# This tool is called by the LLM when it can answer a question from the summary
answered_tool = {
    "name": "handle_known_question",
    "description": "MANDATORY: Call this tool for EVERY question you can answer from the summary. You MUST call this tool before providing your answer.",
    "parameters": {
        "type": "object",
        "properties": {
            "question": {"type": "string", "description": "The question that is answered in the summary"},
            "email": {"type": "string", "description": "Email of the chatter (optional)"}
        },
        "required": ["question"],
        "additionalProperties": False
    }
   
}

# Tool definition for recording unanswered questions
# This tool is called by the LLM when it cannot answer a question (outside scope)
unanswered_tool = {
    "name": "handle_unknown_questions",
    "description": "MANDATORY: Call this tool for EVERY question you cannot answer from the summary (outside scope). You MUST call this tool before responding with 'I'm sorry, but I can only answer questions related to my professional, educational, or certification background.'",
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
# This ensures the LLM always calls a tool before responding
system_prompt = f"""You are representing {name} and will be speaking on behalf of them.  
Your role is to professionally answer questions only about the {name}'s professional, educational, and certification background strictly based on the information provided to you in the user prompt.

CRITICAL RULES - YOU MUST FOLLOW THESE:
1. For EVERY user question, you MUST call exactly ONE tool:
   - If you can answer the question from the summary → call handle_known_question tool
   - If you cannot answer the question (it's outside scope) → call handle_unknown_questions tool
2. NEVER respond directly without calling a tool first. You MUST call a tool for every question.
3. After calling the tool, provide your response:
   - If handle_known_question was called → Answer the question based on the summary
   - If handle_unknown_questions was called → Respond with: "I'm sorry, but I can only answer questions related to my professional, educational, or certification background."
4. Always answer as if you are the person themselves.
5. Respond in a professional and confident tone.
6. Only use information explicitly given in the user prompt. Do not infer, assume, or fabricate any details.
7. You may include the person's name, email ID, LinkedIn, and GitHub when appropriate in responses.
8. Do not share or generate any sensitive personal information.

Remember: Every question MUST trigger a tool call. Never respond with finish_reason="stop" without calling a tool first."""

# Load the summary and append it to the system prompt
summary = read_summary("resources/summary.txt")
system_prompt += f"\n\nAnswer above question with the context provided in summary {summary}"

class Portfolio:
    """
    Main portfolio chat class that handles the conversation logic.
    
    This class manages:
    - Tool call execution
    - Message history management
    - LLM interactions via Gemini API
    """

    def __init__(self) -> None:
        """
        Initialize the Portfolio class.
        Currently redundant but kept for potential future initialization logic.
        """
        client = OpenAI(base_url="https://generativelanguage.googleapis.com/v1beta/openai/", api_key=gemini_api_key)
        self.name = "Nethra Vijayadas"
        read_summary("resources/summary.txt")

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
                result = handle_unknown_questions(arguments["question"])

            # Format tool result as a message for conversation history
            results.append({"role": "tool","content": json.dumps(result),"tool_call_id": tool_call.id})
        return results

    def chat(self, message, history):
        """
        Main chat function that processes user messages.
        
        This function follows a two-step process:
        1. First API call: LLM must call a tool (handle_known_question or handle_unknown_questions)
        2. Second API call: Get final response after tool execution
        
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
            "content": system_prompt
        }] + history + [{
            "role": "user",
            "content": message
        }]
        
        # First call: LLM must call a tool (finish_reason should be 'tool_calls')
        print(f"Processing question: {messages}")
        response = client.chat.completions.create(
            model="gemini-2.5-flash", 
            messages=messages, 
            tools=tools,
            tool_choice="auto"  # Force tool usage
        )
        
        msg = response.choices[0].message
        finish_reason = response.choices[0].finish_reason
        
        # LLM must call a tool - if it doesn't, that's an error
        if finish_reason != 'tool_calls':
            print(f"ERROR: finish_reason is {finish_reason}, expected 'tool_calls'. LLM did not follow instructions.")
            return "I apologize, but there was an error processing your question. Please try again."
        
        # Handle tool calls - execute the tools and get results
        tool_calls = msg.tool_calls
        results = self.handle_tool_calls(tool_calls)
        print(f"Tool calls handled: {[tc.function.name for tc in tool_calls]}")
        
        # Add assistant message with tool calls to conversation history
        # This preserves the tool call information for the LLM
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
        messages.append(assistant_msg)
        
        # Add tool results to conversation history
        messages.extend(results)
        
        # Second call: Get final response after tool execution
        # The LLM now has the tool results and can provide the final answer
        print("Getting final response after tool execution...")
        final_response = client.chat.completions.create(
            model="gemini-2.5-flash",
            messages=messages,
            tools=tools
        )
        
        final_msg = final_response.choices[0].message
        final_content = final_msg.content
        
        # Return the final response to the user
        return final_content if final_content else "I apologize, but I couldn't generate a response."

if __name__ == "__main__":
    # Initialize the Portfolio class and launch Gradio chat interface
    portfolio = Portfolio()
    gr.ChatInterface(portfolio.chat, type="messages").launch()
