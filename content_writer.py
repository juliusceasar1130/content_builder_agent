import os
import json
from pathlib import Path
from typing import Literal
from urllib import error, request

import yaml
from dotenv import load_dotenv
from langchain.chat_models import init_chat_model
from langchain.tools import tool

EXAMPLE_DIR = Path(__file__).parent
load_dotenv(EXAMPLE_DIR / ".env")

DASHSCOPE_BASE_URL = os.environ.get(
    "DASHSCOPE_BASE_URL",
    "https://dashscope.aliyuncs.com/compatible-mode/v1",
)
QWEN_CHAT_MODEL = "qwen3.5-flash"

QWEN_IMAGE_MODEL = "qwen-image-2.0-pro"
QWEN_IMAGE_API_URL = os.environ.get(
    "DASHSCOPE_IMAGE_API_URL",
    "https://dashscope.aliyuncs.com/api/v1/services/aigc/multimodal-generation/generation",
)


def build_chat_model():
    """Create a Qwen chat model through the OpenAI-compatible DashScope endpoint."""
    api_key = os.environ.get("DASHSCOPE_API_KEY") or os.environ.get("OPENAI_API_KEY")
    if not api_key:
        raise ValueError(
            "Set DASHSCOPE_API_KEY before creating the content writer agent."
        )

    return init_chat_model(
        f"openai:{QWEN_CHAT_MODEL}",
        api_key=api_key,
        base_url=DASHSCOPE_BASE_URL,
        use_responses_api=False,
    )


@tool
def web_search(
    query: str,
    max_results: int = 5,
    topic: Literal["general", "news"] = "general",
) -> dict:
    """Search the web for current information.

    Args:
        query: The search query (be specific and detailed)
        max_results: Number of results to return (default: 5)
        topic: "general" for most queries, "news" for current events

    Returns:
        Search results with titles, URLs, and content excerpts.
    """
    try:
        from tavily import TavilyClient

        api_key = os.environ.get("TAVILY_API_KEY")
        if not api_key:
            return {"error": "TAVILY_API_KEY not set"}

        client = TavilyClient(api_key=api_key)
        return client.search(query, max_results=max_results, topic=topic)
    except Exception as e:
        return {"error": f"Search failed: {e}"}


def _save_qwen_image(prompt: str, output_path: Path) -> str:
    """Generate an image with DashScope Qwen and save it to disk."""
    api_key = os.environ.get("DASHSCOPE_API_KEY")
    if not api_key:
        return "Error: DASHSCOPE_API_KEY not set"

    payload = {
        "model": QWEN_IMAGE_MODEL,
        "input": {
            "messages": [
                {
                    "role": "user",
                    "content": [{"text": prompt}],
                }
            ]
        },
        "parameters": {
            "size": "2048*2048",
            "watermark": False,
            "prompt_extend": True,
        },
    }

    req = request.Request(
        QWEN_IMAGE_API_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        },
        method="POST",
    )

    try:
        with request.urlopen(req) as response:
            body = json.loads(response.read().decode("utf-8"))
    except error.HTTPError as e:
        details = e.read().decode("utf-8", errors="replace")
        return f"Error: DashScope request failed ({e.code}): {details}"
    except Exception as e:
        return f"Error: {e}"

    image_url = None
    choices = body.get("output", {}).get("choices", [])
    if choices:
        content = choices[0].get("message", {}).get("content", [])
        for item in content:
            image_url = item.get("image")
            if image_url:
                break

    if not image_url:
        results = body.get("output", {}).get("results", [])
        if results:
            image_url = results[0].get("url")

    if not image_url:
        return "No image generated"

    try:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with request.urlopen(image_url) as image_response:
            output_path.write_bytes(image_response.read())
        return f"Image saved to {output_path}"
    except Exception as e:
        return f"Error: Failed to download image: {e}"


@tool
def generate_cover(prompt: str, slug: str) -> str:
    """Generate a cover image for a blog post.

    Args:
        prompt: Detailed description of the image to generate.
        slug: Blog post slug. Image saves to blogs/<slug>/hero.png
    """
    output_path = EXAMPLE_DIR / "blogs" / slug / "hero.png"
    return _save_qwen_image(prompt=prompt, output_path=output_path)


@tool
def generate_social_image(prompt: str, platform: str, slug: str) -> str:
    """Generate an image for a social media post.

    Args:
        prompt: Detailed description of the image to generate.
        platform: Either "linkedin" or "tweets"
        slug: Post slug. Image saves to <platform>/<slug>/image.png
    """
    output_path = EXAMPLE_DIR / platform / slug / "image.png"
    return _save_qwen_image(prompt=prompt, output_path=output_path)


def load_subagents(config_path: Path) -> list:
    """Load subagent definitions from YAML and wire up tools.

    Unlike `memory` and `skills`, Deep Agents does not load subagents from files by default.
    This helper externalizes configuration so you can edit YAML without changing Python code.
    """
    available_tools = {
        "web_search": web_search,
    }

    with open(config_path) as f:
        config = yaml.safe_load(f)

    subagents = []
    for name, spec in config.items():
        subagent = {
            "name": name,
            "description": spec["description"],
            "system_prompt": spec["system_prompt"],
        }
        if "model" in spec:
            subagent["model"] = spec["model"]
        if "tools" in spec:
            subagent["tools"] = [available_tools[t] for t in spec["tools"]]
        subagents.append(subagent)

    return subagents


from deepagents import create_deep_agent
from deepagents.backends import FilesystemBackend


def create_content_writer():
    """Create a content writer agent configured by filesystem files."""
    return create_deep_agent(
        model=build_chat_model(),
        memory=["/AGENTS.md"],
        skills=["/skills/"],
        tools=[generate_cover, generate_social_image],
        subagents=load_subagents(EXAMPLE_DIR / "subagents.yaml"),
        backend=FilesystemBackend(root_dir=EXAMPLE_DIR, virtual_mode=True),
    )


import sys

from langchain.messages import HumanMessage

if __name__ == "__main__":
    task = (
        " ".join(sys.argv[1:])
        if len(sys.argv) > 1
        else "写个博客，介绍下agent的发展历程"
    )

    agent = create_content_writer()
    result = agent.invoke(
        {"messages": [HumanMessage(content=task)]},
        config={"configurable": {"thread_id": "content-builder-demo"}},
    )

    for msg in result.get("messages", []):
        if hasattr(msg, "content") and msg.content:
            print(msg.content)
