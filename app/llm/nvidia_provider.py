import os

from openai import OpenAI

from app.llm.base import LLMProvider
from app.llm.json_repair import parse_records
from app.llm.prompts import build_extraction_tool, build_system_prompt, build_user_content
from app.models import DocumentType


class NvidiaProvider(LLMProvider):
    """Talks to NVIDIA's OpenAI-compatible NIM endpoint (integrate.api.nvidia.com)."""

    def __init__(self):
        self.client = OpenAI(
            api_key=os.getenv("NVIDIA_API_KEY"),
            base_url="https://integrate.api.nvidia.com/v1",
        )
        self.model = os.getenv("NVIDIA_MODEL", "openai/gpt-oss-20b")

    def extract_records(self, document_type: DocumentType, text: str) -> list[dict]:
        tool = build_extraction_tool(document_type)
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": build_system_prompt(document_type)},
                {"role": "user", "content": build_user_content(text)},
            ],
            tools=[tool],
            tool_choice={"type": "function", "function": {"name": "extract_records"}},
            temperature=0.2,
            top_p=0.7,
            max_tokens=4096,
            stream=False,
            extra_body={"reasoning_effort": "low"},
        )
        tool_call = response.choices[0].message.tool_calls[0]
        return parse_records(tool_call.function.arguments)
