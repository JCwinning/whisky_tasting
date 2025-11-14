import os
import duckdb
import numpy as np
import pandas as pd
import re
from dotenv import load_dotenv
from openai import OpenAI
import json

# --- Configuration ---
load_dotenv()
SILICONFLOW_API_KEY = os.environ.get("SILICONFLOW_API_KEY")
MODELSCOPE_API_KEY = os.environ.get("MODELSCOPE_API_KEY")
#GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")
#print(f"GEMINI_API_KEY in run_model_wf: {GEMINI_API_KEY}")


db_file = "data/whisky_database.duckdb"

# --- Database and Embedding Functions ---


def get_embedding(text: str, api_key: str):
    """Calls the SiliconFlow API to get an embedding for the given text."""
    client = OpenAI(api_key=api_key, base_url="https://api.siliconflow.cn/v1")
    response = client.embeddings.create(model="BAAI/bge-large-zh-v1.5", input=[text])
    return np.array(response.data[0].embedding)


def cosine_similarity(v1, v2):
    """Computes cosine similarity between two vectors."""
    if v1 is None or v2 is None:
        return 0
    return np.dot(v1, v2) / (np.linalg.norm(v1) * np.linalg.norm(v2))


def find_similar_chunks(
    query_embedding,
    db_path,
    table_name,
    text_col,
    embedding_col,
    top_n=10,
):
    """Finds the most similar chunks in the database to the query embedding."""
    try:
        with duckdb.connect(database=db_path, read_only=True) as con:
            df = con.execute(
                f'SELECT "{text_col}", "{embedding_col}" FROM "{table_name}"'
            ).fetchdf()

        if df.empty:
            return "No data found in the database table."

        # Ensure embedding column is of a numeric/array type for similarity calculation
        # This assumes the embedding column is already stored as a list/array of floats
        df["similarity"] = df[embedding_col].apply(
            lambda x: cosine_similarity(query_embedding, np.array(x))
        )

        top_chunks = df.nlargest(top_n, "similarity")

        return "\n\n---\n\n".join(top_chunks[text_col].tolist())
    except Exception as e:
        return f"Error accessing database or calculating similarity: {e}"


def parse_and_validate_embedding(text: str, expected_dim: int):
    """Parses a string to an embedding and validates its dimension."""
    # This function seems to handle string representations of embeddings.
    match = re.search(
        r"((\[(?:-?\d+\.\d+(?:[eE]-?\d+)?(?:\s*,\s*-?\d+\.\d+(?:[eE]-?\d+)?)*)?\]))",
        str(text),
    )
    if match:
        try:
            embedding_str = match.group(1)
            if embedding_str:
                embedding = np.array(
                    [float(x) for x in embedding_str.split(",") if x.strip()]
                )
                if embedding.shape[0] == expected_dim:
                    return embedding
        except (ValueError, IndexError) as e:
            print(f"Error parsing embedding: {e}")
            return None
    return None


# --- RAG Tool for LLM ---


def search_whisky_reviews(query: str, top_n: int = 10):
    """
    Searches for whisky reviews similar to the user's query in the databases.
    This function generates an embedding for the query and uses it to find
    the most similar reviews in the 'whiskyfun_embed'
    Use this tool to answer questions about whiskies, their taste, distillery, age, etc.
    """
    print(f"\n--- Tool: Searching for reviews similar to: '{query}' ---")
    try:
        query_embedding = get_embedding(query, SILICONFLOW_API_KEY)
    except Exception as e:
        return f"Failed to get embedding for query: {e}"

    # Search in whiskyfun_embed
    print("--- Searching in 'whiskyfun_embed' table ---")
    whiskyfun_context = find_similar_chunks(
        query_embedding=query_embedding,
        db_path=db_file,
        table_name="whiskyfun_embed",
        text_col="full",
        embedding_col="bottle_embedding",
        top_n=top_n,
    )

    context = f"Context from Whiskyfun Reviews:\n{whiskyfun_context}"
    print("--- Tool: Found context ---")
    return context


# --- LLM Interaction with Tool Calling ---


def run_conversation(model, client: OpenAI, user_query: str):
    """
    Runs a conversation with the LLM, allowing it to use the RAG tool.
    """
    system_prompt = """You are whisky funny and you are a whisky expert. Your goal is to provide whisky tasting note base on user asks question, use the available tools to find relevant information from the whisky review databases.you do not need to find the exact bottle.just use the given similar whisky tasting notes to write a  whisky tasting note.
    
    If user did not enter whisky name or its not in english then reply:Please provide whisky bottle name in English(中文请选择DrunkTony agent).
    

    whisky tasting note output format:

    get the whisky bottle name from {user_query}

    Colour:

    Nose: 

    Mouth:

    Finish: 

    Comments:
    
    SGP:xxx - xx points.

    Reference:give 3 bottle name and url which come from search result
    """
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_query},
    ]

    tools = [
        {
            "type": "function",
            "function": {
                "name": "search_whisky_reviews",
                "description": "Get information about whisky reviews for a given user query about taste, distillery, age, etc.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "query": {
                            "type": "string",
                            "description": "The user's query to search for similar whisky reviews. For example, 'a peaty and smoky whisky' or 'Lagavulin 16'.",
                        },
                        "top_n": {
                            "type": "integer",
                            "description": "The number of similar reviews to return. Defaults to 10.",
                        },
                    },
                    "required": ["query"],
                },
            },
        }
    ]

    print(f"User Query: {user_query}")

    # First call to the model
    response = client.chat.completions.create(
        model=model,
        messages=messages,
        tools=tools,
        tool_choice="required",
    )
    response_message = response.choices[0].message
    messages.append(response_message)  # Append assistant's reply

    print("--- First API Response ---")
    print(response_message)

    # Check if the model wants to call a tool
    if response_message.tool_calls:
        print("--- Model wants to call a tool ---")
        available_functions = {
            "search_whisky_reviews": search_whisky_reviews,
        }

        for tool_call in response_message.tool_calls:
            function_name = tool_call.function.name
            function_to_call = available_functions[function_name]
            function_args = json.loads(tool_call.function.arguments)

            print(f"Calling function: {function_name} with args: {function_args}")

            function_response = function_to_call(**function_args)

            messages.append(
                {
                    "tool_call_id": tool_call.id,
                    "role": "tool",
                    "name": function_name,
                    "content": function_response,
                }
            )

        # Second call to the model with tool response
        print("\n--- Sending tool response back to model ---")
        second_response = client.chat.completions.create(
            model=model,
            messages=messages,
        )

        print("\n--- Second API Response ---")
        print(second_response.choices[0].message)

        return second_response.choices[0].message.content
    else:
        # If no tool call, return the model's direct response
        return response_message.content

llm_client = OpenAI(
    # api_key=SILICONFLOW_API_KEY,
    api_key=MODELSCOPE_API_KEY,
    base_url="https://api-inference.modelscope.cn/v1",
)


def recommend_whiskies_by_profile(colour: str, nose: str, mouth: str, finish: str, comments: str):
    """
    Recommends 2 whiskies based on colour, nose, mouth, finish, and comments using Qwen3-235B.

    Args:
        colour: The colour description
        nose: The nose/aroma description
        mouth: The mouth/palate description
        finish: The finish description
        comments: Additional comments

    Returns:
        String with 2 whisky recommendations and their reasons based on the tasting profile
    """
    system_prompt = """You are a professional whisky recommendation expert. Based on the user's whisky tasting profile (colour, nose, mouth, finish, comments), recommend 2 similar whiskies.

    Please return recommendations in the following format:

    Recommendation 1: [Whisky Name]
    Reason: [Recommendation reason]

    Recommendation 2: [Whisky Name]
    Reason: [Recommendation reason]

    Ensure the recommendations are relevant to the tasting profile provided."""

    user_query = f"""Based on the following whisky tasting profile, recommend 2 similar whiskies:

    Colour: {colour}
    Nose: {nose}
    Mouth: {mouth}
    Finish: {finish}
    Comments: {comments}

    Please find suitable recommendations using web search."""

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_query},
    ]

    # Debug: Print what's being sent to the second LLM
    print("\n--- DEBUG: Sending to WF recommendation model ---")
    print(f"Colour: {colour[:100]}..." if len(colour) > 100 else f"Colour: {colour}")
    print(f"Nose: {nose[:100]}..." if len(nose) > 100 else f"Nose: {nose}")
    print(f"Mouth: {mouth[:100]}..." if len(mouth) > 100 else f"Mouth: {mouth}")
    print(f"Finish: {finish[:100]}..." if len(finish) > 100 else f"Finish: {finish}")
    print(f"Comments: {comments[:100]}..." if len(comments) > 100 else f"Comments: {comments}")
    print(f"User query length: {len(user_query)}")
    print("--------------------------------------------\n")

    try:
        response = llm_client.chat.completions.create(
            model="Qwen/Qwen3-235B-A22B-Instruct-2507",
            messages=messages,
        )

        full_response = response.choices[0].message.content

        # Extract whisky names and their recommendation reasons
        result = ""
        lines = full_response.split('\n')
        current_recommendation = ""

        for line in lines:
            line = line.strip()
            if line.startswith('Recommendation 1:') or line.startswith('Recommendation 2:'):
                # If we have a previous recommendation, add it to result
                if current_recommendation:
                    result += current_recommendation + '\n\n'
                # Start new recommendation with the name
                whisky_name = line.replace('Recommendation 1:', '').replace('Recommendation 2:', '').strip()
                current_recommendation = whisky_name
            elif line.startswith('Reason:') and current_recommendation:
                # Add the reason to the current recommendation
                reason = line.replace('Reason:', '').strip()
                current_recommendation += '\nReason: ' + reason

        # Add the last recommendation
        if current_recommendation:
            result += current_recommendation

        return result.strip() if result.strip() else full_response

    except Exception as e:
        return f"Recommendation failed: {str(e)}"


if __name__ == "__main__":
    query = "Oban 12 years old"
    a = search_whisky_reviews(query, 10)
    print(a)

    # llm_client = OpenAI(
    #     api_key=MODELSCOPE_API_KEY,
    #     base_url="https://api-inference.modelscope.cn/v1",
    # )

    final_answer = run_conversation(
        model="Zhipuai/glm-4.6", client=llm_client, user_query=query
    )

    print("\n--- Final Answer ---")
    print(final_answer)
