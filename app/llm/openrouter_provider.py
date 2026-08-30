import os

from openai import OpenAI

from app.llm.base import LLMProvider
from app.llm.json_repair import parse_records
from app.llm.prompts import build_extraction_tool, build_system_prompt, build_user_content
from app.models import DocumentType


class OpenRouterProvider(LLMProvider):
    """Talks to OpenRouter's OpenAI-compatible chat completions endpoint."""

    def __init__(self):
        self.client = OpenAI(
            api_key=os.getenv("OPENROUTER_API_KEY"),
            base_url="https://openrouter.ai/api/v1",
        )
        self.model = os.getenv("OPENROUTER_MODEL", "openai/gpt-4o-mini")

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
        )
        tool_call = response.choices[0].message.tool_calls[0]
        return parse_records(tool_call.function.arguments)
