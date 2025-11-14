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
# print(f"SILICONFLOW_API_KEY in run_model_dt: {SILICONFLOW_API_KEY}")
# print(f"MODELSCOPE_API_KEY in run_model_dt: {MODELSCOPE_API_KEY}")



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


def search_whisky_reviews(query: str, top_n: int = 3):
    """
    Searches for whisky reviews similar to the user's query in the databases.
    This function generates an embedding for the query and uses it to find
    the most similar reviews in the 'drinktony_embed'
    Use this tool to answer questions about whiskies, their taste, distillery, age, etc.
    """
    print(f"\n--- Tool: Searching for reviews similar to: '{query}' ---")
    try:
        query_embedding = get_embedding(query, SILICONFLOW_API_KEY)
    except Exception as e:
        return f"Failed to get embedding for query: {e}"

    # Search in drinktony_embed
    print("--- Searching in 'drinktony_embed' table ---")
    drinktony_context = find_similar_chunks(
        query_embedding=query_embedding,
        db_path=db_file,
        table_name="drinktony_embed",
        text_col="full",
        embedding_col="bottle_embedding",
        top_n=top_n,
    )

    context = f"Context from drinktony Reviews:\n{drinktony_context}"
    print("--- Tool: Found context ---")
    return context


# a=search_whisky_reviews("布纳 12年 2009-2022 by Elixir",5)
# print(a)
# --- LLM Interaction with Tool Calling ---


def run_conversation(model, client: OpenAI, user_query: str):
    """
    Runs a conversation with the LLM, allowing it to use the RAG tool.
    """
    system_prompt = """You are drunk Tony. Your goal is to provide whisky tasting note base on user asks question, use the available tools to find relevant information from the whisky review databases.you do not need to find the exact bottle.just use the given similar whisky tasting notes to write a  whisky tasting note.
    If user did not enter whisky name or its not in Chinese then reply:请提供威士忌中文名字(please input Chinese,for English please select other agent)。
    
    whisky tasting note output format:

    威士忌名字

    闻香:

    品味: 

    打分:

    以下为打分标准：

    90-100:【一定要试】

    80-89:【推荐一试】

    70-79:【可以一试】

    60-69:【可试可不试】

    <60:【不是我杯茶】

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
                            "description": "The user's query to search for similar whisky reviews. user input chinese name, please search by chinses name.",
                        },
                        "top_n": {
                            "type": "integer",
                            "description": "The number of similar reviews to return. Defaults to 3.",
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
        print(f"DEBUG: messages sent to the second response: {messages}")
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


def recommend_whiskies_by_profile(aroma: str, taste: str):
    """
    Recommends 2 whiskies based on aroma and taste profile using DeepSeek-V3.1 with web search.

    Args:
        aroma: The aroma description (闻香)
        taste: The taste description (品味)

    Returns:
        String with 2 whisky recommendations based on the aroma and taste profile
    """
    system_prompt = """你是一个专业的威士忌推荐专家。基于用户提供的闻香和品味特征，请推荐2款相似的威士忌。

    请按照以下格式返回推荐结果：

    推荐1: [威士忌名称]
    原因: [推荐理由]

    推荐2: [威士忌名称]
    原因: [推荐理由]

    请确保推荐的理由与用户提供的闻香和品味特征相关。"""

    user_query = f"""基于以下威士忌特征推荐2款相似的威士忌：

    闻香: {aroma}
    品味: {taste}

    请使用网络搜索找到合适的推荐。"""

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_query},
    ]

    # Debug: Print what's being sent to the second LLM
    print("\n--- DEBUG: Sending to recommendation model ---")
    print(f"Aroma (闻香): {aroma[:100]}..." if len(aroma) > 100 else f"Aroma (闻香): {aroma}")
    print(f"Taste (品味): {taste[:100]}..." if len(taste) > 100 else f"Taste (品味): {taste}")
    print(f"User query length: {len(user_query)}")
    print("-----------------------------------------\n")

    try:
        response = llm_client.chat.completions.create(
            model="deepseek-ai/DeepSeek-V3.1",
            messages=messages,
        )

        full_response = response.choices[0].message.content

        # Extract whisky names and their recommendation reasons
        result = ""
        lines = full_response.split('\n')
        current_recommendation = ""

        for line in lines:
            line = line.strip()
            if line.startswith('推荐1:') or line.startswith('推荐2:'):
                # If we have a previous recommendation, add it to result
                if current_recommendation:
                    result += current_recommendation + '\n\n'
                # Start new recommendation with the name
                whisky_name = line.replace('推荐1:', '').replace('推荐2:', '').strip()
                current_recommendation = whisky_name
            elif line.startswith('原因:') and current_recommendation:
                # Add the reason to the current recommendation
                reason = line.replace('原因:', '').strip()
                current_recommendation += '\n原因: ' + reason

        # Add the last recommendation
        if current_recommendation:
            result += current_recommendation

        return result.strip() if result.strip() else full_response

    except Exception as e:
        return f"推荐失败: {str(e)}"


if __name__ == "__main__":
    query = "布纳 12年 2009-2022 by Elixir"

    a = search_whisky_reviews(query, 3)

    print(a)

    print("\n____________________________________--")

    final_answer = run_conversation(
        model="deepseek-ai/DeepSeek-V3.1", client=llm_client, user_query=query
    )

    print("\n--- Final Answer ---")
    print(final_answer)
