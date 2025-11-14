import streamlit as st
import os
import re
import datetime
import json
import urllib.parse
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Import model runners
from run_model_dt import run_conversation as run_dt_conversation
from run_model_wf import run_conversation as run_wf_conversation
from run_model_wn import run_conversation as run_wn_conversation

from run_model_dt import recommend_whiskies_by_profile as recommend_dt
from run_model_wf import recommend_whiskies_by_profile as recommend_wf
from run_model_wn import recommend_whiskies_by_profile as recommend_wn

from run_model_dt import llm_client as dt_client
from run_model_wf import llm_client as wf_client
from run_model_wn import llm_client as wn_client

# Rate limiting settings
RATE_LIMIT_FILE = "rate_limit.json"
MAX_RUNS_PER_DAY = 80


def get_rate_limit_data():
    try:
        with open(RATE_LIMIT_FILE, "r") as f:
            data = json.load(f)
            # Ensure keys exist
            if "date" not in data or "count" not in data:
                return {"date": str(datetime.date.today()), "count": 0}
            return data
    except (FileNotFoundError, json.JSONDecodeError):
        return {"date": str(datetime.date.today()), "count": 0}


def save_rate_limit_data(data):
    with open(RATE_LIMIT_FILE, "w") as f:
        json.dump(data, f)


def encode_url_match(match):
    url = match.group(0)
    # Handle URLs that might have spaces or special characters
    # First, we need to properly encode the URL for use in href attribute
    try:
        # Encode spaces in the URL as %20 for the href attribute
        full_url = url.replace(" ", "%20")

        # Ensure the URL has a scheme
        if not full_url.startswith(("http://", "https://")):
            full_url = "http://" + full_url

        # Parse and encode the URL properly
        parts = urllib.parse.urlsplit(full_url)

        # Properly encode all components, handling international characters
        scheme = parts.scheme
        netloc = parts.netloc.encode("idna").decode(
            "ascii"
        )  # Handle international domain names
        path = urllib.parse.quote(parts.path, safe="/%")
        query = urllib.parse.quote(parts.query, safe="=&?/% ")
        fragment = urllib.parse.quote(parts.fragment, safe="/%")

        # Reconstruct the URL
        encoded_url = urllib.parse.urlunsplit((scheme, netloc, path, query, fragment))

        return f'<a href="{encoded_url}" target="_blank">{url}</a>'
    except Exception:
        # If encoding fails, return the original URL in a link, ensuring scheme is present
        safe_url = full_url if "full_url" in locals() else url
        if not safe_url.startswith(("http://", "https://")):
            safe_url = "http://" + safe_url
        return f'<a href="{safe_url}" target="_blank">{url}</a>'


# Set page config
st.set_page_config(
    page_title="AI Tasting",
    page_icon="https://drinktony.netlify.app/profile003.jpg",
    layout="wide",
)

# Custom CSS to increase font size
st.markdown(
    """
    <style>
    html, body, [class*="css"] {
        font-size: 1.3em !important;
    }
    h1 {
        font-size: 2.2em !important;
    }
    h2 {
        font-size: 1.8em !important;
    }
    h3 {
        font-size: 1.6em !important;
    }
    button {
        font-size: 1.3em !important;
    }
    input, textarea {
        font-size: 1.3em !important;
    }
    [data-testid="stSidebar"] h1, [data-testid="stSidebar"] h2 {
        margin-top: -4rem;
    }
    </style>
    </style>
    """,
    unsafe_allow_html=True,
)

# App title
# st.title("AI Tasting")

# Initialize session state
if "result" not in st.session_state:
    st.session_state.result = ""
if "rate_limit_exceeded" not in st.session_state:
    st.session_state.rate_limit_exceeded = False
if "recommendations" not in st.session_state:
    st.session_state.recommendations = ""
if "show_recommend_button" not in st.session_state:
    st.session_state.show_recommend_button = False

with st.sidebar:
    st.header("AI Tasting")

    # Model selection
    model = st.selectbox(
        "Select Agent",
        options=["dt", "wf", "wn"],
        format_func=lambda x: {
            "dt": "DrunkTony",
            "wf": "WhiskyFunny",
            "wn": "WhiskyNotebook",
        }[x],
    )

    # Whisky input
    if model == "dt":
        query = st.text_area(
            "请输入您想品鉴的威士忌:", placeholder="比如，麦卡伦18年", height=150
        )
    else:
        query = st.text_area(
            "Enter the whisky name:", placeholder="e.g., Macallan 18", height=150
        )

    # Generate button
    generate_button = st.button("Generate Tasting Note")

    # Display model specifications
    if model == "dt":
        st.markdown(
            "[Drunk Tony AI spec]  \n"
            "Base：Qwen3-235B  \n"
            "RAG: 2020-2025 1.2K bottle reviews from  \n"
            "https://drinktony.netlify.app"
        )
    elif model == "wf":
        st.markdown(
            "[whisky funny AI spec]  \n"
            "Base：Qwen3-235B  \n"
            "RAG:2010-2025 20K bottle reviews from  \n"
            "https://www.whiskyfun.com/"
        )
    elif model == "wn":
        st.markdown(
            "[whisky notebook AI spec]  \n"
            "Base：Zhipuai/glm-4.6   \n"
            "RAG: 2010-2025 5K bottle reviews from  \n"
            "https://www.whiskynotes.be/"
        )

    # Contact info
    st.markdown("Contact: jcflyingco@outlook.com")

# Main content area
st.markdown(
    "<h2 style='margin-top: -4rem;'>Tasting Note</h2>",
    unsafe_allow_html=True,
)


if generate_button:
    # Rate limiting check
    rate_limit_data = get_rate_limit_data()
    today = str(datetime.date.today())

    if rate_limit_data["date"] != today:
        rate_limit_data = {"date": today, "count": 0}

    if rate_limit_data["count"] >= MAX_RUNS_PER_DAY:
        st.session_state.rate_limit_exceeded = True
        st.session_state.result = "Too much drink for today. Come back tomorrow"
    else:
        st.session_state.rate_limit_exceeded = False

        if not query:
            if model == "dt":
                st.session_state.result = "请您输入想品鉴的威士忌名字"
            else:
                st.session_state.result = "Please enter a whisky name."
        else:
            # Increment rate limit count
            rate_limit_data["count"] += 1
            save_rate_limit_data(rate_limit_data)

            # Run the selected model
            with st.spinner("Generating tasting note..."):
                try:
                    if model == "dt":
                        # DrunkTony
                        result = run_dt_conversation(
                            model="Qwen/Qwen3-235B-A22B-Instruct-2507",
                            client=dt_client,
                            user_query=query,
                        )
                        if result.strip() == "":
                            st.session_state.result = "抱歉。我还没喝过这么好的酒。"
                            st.session_state.show_recommend_button = False
                        else:
                            st.session_state.result = result
                            st.session_state.show_recommend_button = True
                    elif model == "wf":
                        # WhiskyFunny
                        result = run_wf_conversation(
                            model="Qwen/Qwen3-235B-A22B-Instruct-2507",
                            client=wf_client,
                            user_query=query,
                        )
                        if result.strip() == "":
                            st.session_state.result = (
                                "Sorry. I have not try such good one"
                            )
                            st.session_state.show_recommend_button = False
                        else:
                            st.session_state.result = result
                            st.session_state.show_recommend_button = True
                    elif model == "wn":
                        # WhiskyNotebook
                        result = run_wn_conversation(
                            model="ZhipuAI/GLM-4.5",
                            client=wn_client,
                            user_query=query,
                        )
                        if result.strip() == "":
                            st.session_state.result = (
                                "Sorry. I have not try such good one"
                            )
                            st.session_state.show_recommend_button = False
                        else:
                            st.session_state.result = result
                            st.session_state.show_recommend_button = True
                except Exception as e:
                    st.session_state.result = f"Error generating tasting note: {str(e)}"

# Display result
if st.session_state.rate_limit_exceeded:
    st.warning(st.session_state.result)
elif st.session_state.result:
    # Replace URLs with clickable links
    # Handle URLs with spaces more precisely
    def encode_url_match(match):
        url = match.group(0)
        # Encode URL safely: spaces → %20, Unicode preserved
        safe_url = urllib.parse.quote(url, safe=":/#?&=%")
        return f'<a href="{safe_url}" target="_blank">{url}</a>'

    pattern = r"https?://[^\s]+(?: [^\s]+)*"
    result_html = re.sub(pattern, encode_url_match, st.session_state.result)
    result_html = result_html.replace("\n", "<br>")

    st.markdown(
        f'<div style="white-space: pre-wrap; word-wrap: break-word;">{result_html}</div>',
        unsafe_allow_html=True,
    )

# Recommendation button and display
if st.session_state.show_recommend_button and st.session_state.result:
    st.markdown("---")

    # Recommend button
    if st.button("AI Recommend", key="recommend_button", help="Get AI-powered whisky recommendations based on this tasting note"):
        with st.spinner("Generating recommendations..."):
            try:
                tasting_text = st.session_state.result
                recommendations = ""

                if model == "dt":
                    # DrunkTony: Extract 闻香 and 品味
                    aroma = ""
                    taste = ""

                    if "闻香:" in tasting_text:
                        aroma_part = (
                            tasting_text.split("闻香:")[1].split("品味:")[0]
                            if "品味:" in tasting_text
                            else tasting_text.split("闻香:")[1]
                        )
                        aroma = aroma_part.strip()

                    if "品味:" in tasting_text:
                        taste_part = (
                            tasting_text.split("品味:")[1].split("打分:")[0]
                            if "打分:" in tasting_text
                            else tasting_text.split("品味:")[1]
                        )
                        taste = taste_part.strip()

                    # Debug: Print what's extracted for recommendations
                    print("\n--- DEBUG: Extracted for recommendation ---")
                    print(f"Aroma: {aroma[:150]}..." if len(aroma) > 150 else f"Aroma: {aroma}")
                    print(f"Taste: {taste[:150]}..." if len(taste) > 150 else f"Taste: {taste}")
                    print("----------------------------------------\n")

                    recommendations = recommend_dt(aroma, taste)

                elif model == "wf":
                    # WhiskyFunny: Extract Colour, Nose, Mouth, Finish, Comments
                    colour = ""
                    nose = ""
                    mouth = ""
                    finish = ""
                    comments = ""

                    if "Colour:" in tasting_text:
                        colour_part = (
                            tasting_text.split("Colour:")[1].split("Nose:")[0]
                            if "Nose:" in tasting_text
                            else tasting_text.split("Colour:")[1]
                        )
                        colour = colour_part.strip()

                    if "Nose:" in tasting_text:
                        nose_part = (
                            tasting_text.split("Nose:")[1].split("Mouth:")[0]
                            if "Mouth:" in tasting_text
                            else tasting_text.split("Nose:")[1]
                        )
                        nose = nose_part.strip()

                    if "Mouth:" in tasting_text:
                        mouth_part = (
                            tasting_text.split("Mouth:")[1].split("Finish:")[0]
                            if "Finish:" in tasting_text
                            else tasting_text.split("Mouth:")[1]
                        )
                        mouth = mouth_part.strip()

                    if "Finish:" in tasting_text:
                        finish_part = (
                            tasting_text.split("Finish:")[1].split("Comments:")[0]
                            if "Comments:" in tasting_text
                            else tasting_text.split("Finish:")[1]
                        )
                        finish = finish_part.strip()

                    if "Comments:" in tasting_text:
                        comments_part = (
                            tasting_text.split("Comments:")[1].split("SGP:")[0]
                            if "SGP:" in tasting_text
                            else tasting_text.split("Comments:")[1]
                        )
                        comments = comments_part.strip()

                    # Debug: Print what's extracted for WF recommendations
                    print("\n--- DEBUG: WF Extracted for recommendation ---")
                    print(f"Colour: {colour[:100]}..." if len(colour) > 100 else f"Colour: {colour}")
                    print(f"Nose: {nose[:100]}..." if len(nose) > 100 else f"Nose: {nose}")
                    print(f"Mouth: {mouth[:100]}..." if len(mouth) > 100 else f"Mouth: {mouth}")
                    print(f"Finish: {finish[:100]}..." if len(finish) > 100 else f"Finish: {finish}")
                    print(f"Comments: {comments[:100]}..." if len(comments) > 100 else f"Comments: {comments}")
                    print("----------------------------------------------\n")

                    recommendations = recommend_wf(colour, nose, mouth, finish, comments)

                elif model == "wn":
                    # WhiskyNotebook: Extract Nose, Mouth, Finish
                    nose = ""
                    mouth = ""
                    finish = ""

                    if "Nose:" in tasting_text:
                        nose_part = (
                            tasting_text.split("Nose:")[1].split("Mouth:")[0]
                            if "Mouth:" in tasting_text
                            else tasting_text.split("Nose:")[1]
                        )
                        nose = nose_part.strip()

                    if "Mouth:" in tasting_text:
                        mouth_part = (
                            tasting_text.split("Mouth:")[1].split("Finish:")[0]
                            if "Finish:" in tasting_text
                            else tasting_text.split("Mouth:")[1]
                        )
                        mouth = mouth_part.strip()

                    if "Finish:" in tasting_text:
                        finish_part = (
                            tasting_text.split("Finish:")[1].split("Score:")[0]
                            if "Score:" in tasting_text
                            else tasting_text.split("Finish:")[1]
                        )
                        finish = finish_part.strip()

                    # Debug: Print what's extracted for WN recommendations
                    print("\n--- DEBUG: WN Extracted for recommendation ---")
                    print(f"Nose: {nose[:100]}..." if len(nose) > 100 else f"Nose: {nose}")
                    print(f"Mouth: {mouth[:100]}..." if len(mouth) > 100 else f"Mouth: {mouth}")
                    print(f"Finish: {finish[:100]}..." if len(finish) > 100 else f"Finish: {finish}")
                    print("----------------------------------------------\n")

                    recommendations = recommend_wn(nose, mouth, finish)

                # Store and display recommendations
                st.session_state.recommendations = recommendations

            except Exception as e:
                st.session_state.recommendations = f"Recommendation failed: {str(e)}"

    # Display recommendations if they exist
    if st.session_state.recommendations:
        st.markdown("### AI Recommendations")
        recommendations_html = st.session_state.recommendations.replace("\n", "<br>")
        st.markdown(
            f'<div style="background-color: #f8f9fa; padding: 15px; border-radius: 5px; border-left: 4px solid #007bff; white-space: pre-wrap; word-wrap: break-word;">{recommendations_html}</div>',
            unsafe_allow_html=True,
        )

# else:
#    st.info("Enter a whisky name and click 'Generate Tasting Note' to get started.")
