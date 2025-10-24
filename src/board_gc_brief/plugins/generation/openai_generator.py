"""OpenAI-powered brief generator plugin."""
import json
from pathlib import Path
from datetime import datetime
from typing import Optional
from jinja2 import Environment, FileSystemLoader
from openai import AsyncOpenAI
from pydantic import BaseModel

from board_gc_brief.models import Brief, BriefInput, Option, Risk, IRACAnalysis
from board_gc_brief.core.interfaces import BriefGeneratorPlugin
from board_gc_brief.utils.timezone import get_chicago_time


class OpenAIGeneratorPlugin(BriefGeneratorPlugin):
    """OpenAI-powered brief generator using structured outputs."""

    def __init__(
        self,
        api_key: str,
        model: str = "gpt-4o",
        temperature: float = 0.2,
        max_tokens: int = 3000,
        base_url: Optional[str] = None
    ):
        """Initialize OpenAI generator.
        
        Args:
            api_key: OpenAI API key
            model: Model to use (default: gpt-4o)
            temperature: Sampling temperature (default: 0.2)
            max_tokens: Maximum tokens to generate (default: 3000)
            base_url: Optional custom API base URL
        """
        self.client = AsyncOpenAI(api_key=api_key, base_url=base_url)
        self.model = model
        self.temperature = temperature
        self.max_tokens = max_tokens
        
        # Load Jinja2 templates
        templates_dir = Path(__file__).parent.parent.parent / "templates"
        self.env = Environment(loader=FileSystemLoader(templates_dir))
        
    async def generate(self, input_data: BriefInput) -> Brief:
        """Generate a brief from input data using OpenAI.
        
        Args:
            input_data: Validated brief input
            
        Returns:
            Generated Brief object
        """
        # Determine if IRAC analysis should be included
        include_irac = input_data.include_irac
        if include_irac is None:
            # AI auto-detects if IRAC is needed
            include_irac = await self._should_include_irac(
                input_data.topic,
                input_data.bullets
            )
        
        # Render prompts from templates
        system_prompt = self.env.get_template("system_prompt.j2").render(
            include_irac=include_irac,
            include_counterarguments=input_data.include_counterarguments
        )
        
        user_prompt = self.env.get_template("user_prompt.j2").render(
            topic=input_data.topic,
            bullets=input_data.bullets,
            include_irac=include_irac,
            include_counterarguments=input_data.include_counterarguments
        )
        
        # Define response schema matching Brief model
        response_format = {
            "type": "json_schema",
            "json_schema": {
                "name": "brief_response",
                "strict": True,
                "schema": {
                    "type": "object",
                    "properties": {
                        "bluf": {"type": "string"},
                        "options": {
                            "type": "array",
                            "items": {
                                "type": "object",
                                "properties": {
                                    "title": {"type": "string"},
                                    "description": {"type": "string"},
                                    "pros": {"type": "array", "items": {"type": "string"}},
                                    "cons": {"type": "array", "items": {"type": "string"}}
                                },
                                "required": ["title", "description", "pros", "cons"],
                                "additionalProperties": False
                            }
                        },
                        "risks": {
                            "type": "array",
                            "items": {
                                "type": "object",
                                "properties": {
                                    "description": {"type": "string"},
                                    "mitigation": {"type": "string"},
                                    "severity": {"type": "string", "enum": ["low", "medium", "high", "critical"]}
                                },
                                "required": ["description", "mitigation", "severity"],
                                "additionalProperties": False
                            }
                        },
                        "suggested_ask": {"type": "string"},
                        "irac": {
                            "type": ["object", "null"],
                            "properties": {
                                "issue": {"type": "string"},
                                "rule": {"type": "string"},
                                "application": {"type": "string"},
                                "conclusion": {"type": "string"}
                            },
                            "required": ["issue", "rule", "application", "conclusion"],
                            "additionalProperties": False
                        }
                    },
                    "required": ["bluf", "options", "risks", "suggested_ask", "irac"],
                    "additionalProperties": False
                }
            }
        }
        
        # Call OpenAI API
        response = await self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            temperature=self.temperature,
            max_tokens=self.max_tokens,
            response_format=response_format
        )
        
        # Parse response
        content = response.choices[0].message.content
        data = json.loads(content)
        
        # Build Brief object
        brief = Brief(
            topic=input_data.topic,
            bluf=data["bluf"],
            options=[Option(**opt) for opt in data["options"]],
            risks=[Risk(**risk) for risk in data["risks"]],
            suggested_ask=data["suggested_ask"],
            irac=IRACAnalysis(**data["irac"]) if data["irac"] else None,
            author=input_data.author,
            tags=input_data.tags,
            created_at=get_chicago_time(),
            version=1
        )
        
        return brief
    
    async def _should_include_irac(self, topic: str, bullets: list[str]) -> bool:
        """Auto-detect if IRAC analysis is needed for this topic.
        
        Args:
            topic: Brief topic
            bullets: Input bullets
            
        Returns:
            True if IRAC analysis should be included
        """
        detection_prompt = f"""Does this topic require legal analysis?

Topic: {topic}

Context:
{chr(10).join(f"- {bullet}" for bullet in bullets)}

Answer with a single word: YES or NO."""

        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": detection_prompt}],
                temperature=0,
                max_tokens=10
            )
            
            answer = response.choices[0].message.content.strip().upper()
            return answer == "YES"
        except Exception:
            # Fallback to False if detection fails
            return False
