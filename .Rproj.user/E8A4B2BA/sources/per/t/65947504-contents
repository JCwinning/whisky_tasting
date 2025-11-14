# source .venv/bin/activate
# uv add shiny dotenv datetime  brand-yml libsass

# uv run python -m shiny run --host 0.0.0.0 --port 8000

from shiny import App, render, ui, reactive
from shiny.ui import tags
import os
from dotenv import load_dotenv
import re
import datetime
import json
import urllib.parse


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

# Global variables
last_tasting_result = ""
recommend_clicked = False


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
    if not url.startswith(("http://", "https://")):
        full_url = "http://" + url
    else:
        full_url = url

    try:
        # Parse the URL using urlsplit for efficiency and correctness
        parts = urllib.parse.urlsplit(full_url)

        # Properly encode all components, handling international characters
        scheme = parts.scheme
        netloc = parts.netloc.encode("idna").decode(
            "ascii"
        )  # Handle international domain names
        path = urllib.parse.quote(parts.path, safe="/%")
        query = urllib.parse.quote(parts.query, safe="=&?/%")
        fragment = urllib.parse.quote(parts.fragment, safe="/%")

        # Reconstruct the URL
        encoded_url = urllib.parse.urlunsplit((scheme, netloc, path, query, fragment))

        return f'<a href="{encoded_url}" target="_blank">{url}</a>'
    except Exception:
        # If encoding fails, return the original URL in a link, ensuring scheme is present
        return f'<a href="{full_url}" target="_blank">{url}</a>'


# App UI
app_ui = ui.page_fluid(
    ui.head_content(
        ui.tags.link(
            rel="icon",
            type="image/png",
            sizes="16x16",
            href="https://drinktony.netlify.app/profile003.jpg",
        )
    ),
    ui.tags.style("body { font-size: 1.2em; }"),
    ui.layout_sidebar(
        ui.sidebar(
            ui.h2("AI Tasting"),
            ui.input_select(
                "model",
                "Select Agent",
                {
                    "dt": "DrunkTony",
                    "wf": "WhiskyFunny",
                    "wn": "WhiskyNotebook",
                },
            ),
            ui.output_ui("query_ui"),
            ui.input_action_button("submit", "Generate Tasting Note"),
            ui.hr(),
            ui.output_ui("spec_output"),
            ui.p("Contact:jcflyingco@outlook.com"),
            width=375,
        ),
        ui.h3("Tasting Note"),
        ui.output_ui("tasting_output"),
        ui.hr(),
        ui.output_ui("recommend_button_ui"),
        ui.output_ui("recommendation_output"),
    ),
    # theme=ui.Theme.from_brand(__file__),
)


# App Server
def server(input, output, session):
    @output
    @render.ui
    def spec_output():
        if input.model() == "dt":
            return ui.HTML(
                "[Drunk Tony AI spec]<br>"
                "Base：Qwen3-235B<br>"
                "RAG: 2020-2025 1.2K bottle reviews from<br>"
                "https://drinktony.netlify.app"
            )
        elif input.model() == "wf":
            return ui.HTML(
                "[whisky funny AI spec]<br>"
                "Base：Qwen3-235B<br>"
                "RAG:2010-2025 20K bottle reviews from<br>"
                "https://www.whiskyfun.com/"
            )
        elif input.model() == "wn":
            return ui.HTML(
                "[whisky notebook AI spec]<br>"
                "Base：Zhipuai/glm-4.6<br>"
                "RAG: 2010-2025 5K bottle reviews from<br>"
                "https://www.whiskynotes.be/"
            )
        else:
            return None

    @output
    @render.ui
    def query_ui():
        if input.model() == "dt":
            return ui.input_text_area(
                "query",
                "请输入您想品鉴的威士忌:",
                placeholder="比如，麦卡伦18年",
                rows=4,
            )
        else:
            return ui.input_text_area(
                "query",
                "Enter the whisky name:",
                placeholder="e.g., Macallan 18",
                rows=4,
            )

    @output
    @render.ui
    @reactive.event(input.submit, ignore_none=False)
    def tasting_output():
        global last_tasting_result

        # Rate limiting check
        rate_limit_data = get_rate_limit_data()
        today = str(datetime.date.today())

        if rate_limit_data["date"] != today:
            rate_limit_data = {"date": today, "count": 0}

        if rate_limit_data["count"] >= MAX_RUNS_PER_DAY:
            return ui.p("Too much drink for today. Come back tomorrow")

        query = input.query()
        model = input.model()

        if not query:
            if model == "dt":
                return ui.p("请您输入想品鉴的威士忌名字")
            else:
                return ui.p("Please enter a whisky name.")

        # Increment rate limit count
        rate_limit_data["count"] += 1
        save_rate_limit_data(rate_limit_data)

        result = ""
        if model == "dt":
            # DrunkTony
            notification_id = ui.notification_show(
                "Running DrunkTony model...", duration=None, close_button=True
            )
            try:
                result = run_dt_conversation(
                    model="Qwen/Qwen3-235B-A22B-Instruct-2507",
                    client=dt_client,
                    user_query=query,
                )
            finally:
                ui.notification_remove(notification_id)
            if result.strip() == "":
                return ui.p("抱歉。我还没喝过这么好的酒。")
        elif model == "wf":
            # WhiskyFunny
            notification_id = ui.notification_show(
                "Running WhiskyFunny model...", duration=None, close_button=True
            )
            try:
                result = run_wf_conversation(
                    model="Qwen/Qwen3-235B-A22B-Instruct-2507",
                    client=wf_client,
                    user_query=query,
                )
            finally:
                ui.notification_remove(notification_id)
            if result.strip() == "":
                return ui.p("Sorry. I have not try such good one")
        elif model == "wn":
            # WhiskyNotebook
            notification_id = ui.notification_show(
                "Running WhiskyNotebook model...", duration=None, close_button=True
            )
            try:
                result = run_wn_conversation(
                    model="ZhipuAI/GLM-4.5",
                    client=wn_client,
                    user_query=query,
                )
            finally:
                ui.notification_remove(notification_id)
            if result.strip() == "":
                return ui.p("Sorry. I have not try such good one")

        # Store for recommendation
        last_tasting_result = result

        if result:
            # Replace URLs with clickable links
            result_html = re.sub(
                r"""(?:https?://|www\.)[^\s<>'']+(?: [^\s<>'']+)*""",
                encode_url_match,
                result,
            )
            # Replace newlines with <br> for HTML
            result_html = result_html.replace("\n", "<br>")
            return ui.HTML(
                f'<div style="white-space: pre-wrap; word-wrap: break-word;">{result_html}</div>'
            )

        return ui.p("Please select a model.")

    @output
    @render.ui
    @reactive.event(input.submit, ignore_none=False)
    def recommend_button_ui():
        global last_tasting_result

        if last_tasting_result and last_tasting_result.strip():
            return ui.div(
                ui.input_action_button(
                    "recommend", "AI Recommend", class_="btn-primary"
                ),
                style="text-align: left; margin-bottom: 10px;",
            )
        else:
            return ui.HTML("")

    @output
    @render.ui
    def recommendation_output():
        global last_tasting_result

        # Only execute when recommend button is actually clicked (input.recommend() > 0)
        if input.recommend() == 0:
            return ui.HTML("")

        tasting_text = last_tasting_result
        model = input.model()

        if not tasting_text:
            return ui.HTML("")

        # Show loading notification
        notification_id = ui.notification_show(
            "Generating recommendations..." if model != "dt" else "正在生成AI推荐...",
            duration=None,
            close_button=True,
        )

        try:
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

                # if not aroma and not taste:
                #    return ui.p("无法从品鉴笔记中提取闻香和品味信息。")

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

                # if not any([colour, nose, mouth, finish, comments]):
                #    return ui.p("Could not extract tasting profile information.")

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

                # if not any([nose, mouth, finish]):
                #    return ui.p("Could not extract tasting profile information.")

                recommendations = recommend_wn(nose, mouth, finish)

            # Format the recommendation result
            if recommendations:
                # Replace newlines with <br> for HTML display
                recommendations_html = recommendations.replace("\n", "<br>")
                return ui.HTML(
                    f'<div style="background-color: #f8f9fa; padding: 15px; border-radius: 5px; border-left: 4px solid #007bff; white-space: pre-wrap; word-wrap: break-word;">{recommendations_html}</div>'
                )
            else:
                return ui.p(
                    "Failed to generate recommendations. Please try again."
                    if model != "dt"
                    else "未能生成推荐，请稍后重试。"
                )
        except Exception as e:
            return ui.p(
                f"Recommendation failed: {str(e)}"
                if model != "dt"
                else f"推荐生成失败: {str(e)}"
            )
        finally:
            ui.notification_remove(notification_id)


app = App(app_ui, server)
