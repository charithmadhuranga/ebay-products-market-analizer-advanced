from typing import TypedDict, List, Dict, Any
from langgraph.graph import StateGraph, END
from langchain_google_genai import ChatGoogleGenerativeAI
import os

class AgentState(TypedDict):
    search_query: str
    scraped_data: List[Dict[str, Any]]
    analysis: str

def analyze_data(state: AgentState):
    """
    Analyzes the scraped data using Google Gemini.
    """
    print("--- Analysis: Analyzing Data with Gemini... ---")
    data = state['scraped_data']
    query = state['search_query']
    
    if not data:
        return {"analysis": "No data found to analyze."}

    # Prepare a summary of the data for the LLM (limit to first 20 items to save tokens)
    data_summary = "\n".join([f"- {item['Product Name']}: {item['Price']}" for item in data[:20]])
    
    prompt = f"""
    You are an expert market analyst. I have scraped eBay for "{query}".
    Here are the top results:
    {data_summary}
    
    Please provide a detailed market analysis formatted in HTML. 
    Use <h3> for section headers, <ul>/<li> for lists, and <p> for paragraphs.
    Do not include <html>, <head>, or <body> tags.
    
    Sections to cover:
    1. Price Range
    2. Trends (brands, specs)
    3. Buying Recommendation
    """
    
    try:
        llm = ChatGoogleGenerativeAI(model="gemini-3-flash-preview", google_api_key=os.environ.get("GOOGLE_API_KEY"))
        response = llm.invoke(prompt)
        content = response.content
        
        # Robust content extraction
        final_text = ""
        if isinstance(content, str):
            final_text = content
        elif isinstance(content, list):
            for part in content:
                if isinstance(part, dict):
                    final_text += part.get('text', '')
                elif hasattr(part, 'text'):
                    final_text += part.text
                else:
                    final_text += str(part)
        else:
            final_text = str(content)
            
        return {"analysis": final_text}
    except Exception as e:
        print(f"--- Analysis: Error during Gemini analysis: {e} ---")
        return {"analysis": f"Failed to analyze with Gemini: {e}"}

def build_analysis_graph():
    """Builds the LangGraph workflow for analysis."""
    workflow = StateGraph(AgentState)
    
    # We only need the analysis node here, as scraping is handled externally or could be another node
    workflow.add_node("analyst", analyze_data)
    
    workflow.set_entry_point("analyst")
    workflow.add_edge("analyst", END)
    
    return workflow.compile()
