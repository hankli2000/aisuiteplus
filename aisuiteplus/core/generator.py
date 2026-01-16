"""
Generator agent for ACE system.
Generates answers to questions using playbook and reflection.
Adapted to use aisuite Client instead of OpenAI client.
"""

import json
import re
import time
from datetime import datetime
from typing import Dict, List, Tuple, Optional, Any
from ..prompts.generator import GENERATOR_PROMPT


class Generator:
    """
    Generator agent that produces answers to questions using knowledge
    from a playbook and previous reflections.
    """

    def __init__(self, aisuite_client, model: str, max_tokens: int = 4096):
        """
        Initialize the Generator agent.

        Args:
            aisuite_client: aisuite Client instance for LLM calls
            model: Model name in format 'provider:model' (e.g., 'openai:gpt-4o')
            max_tokens: Maximum tokens for generation
        """
        self.client = aisuite_client
        self.model = model
        self.max_tokens = max_tokens

    def generate(
        self,
        question: str,
        playbook: str,
        context: str = "",
        reflection: str = "(empty)",
        use_json_mode: bool = False,
        call_id: str = "gen",
        log_dir: Optional[str] = None
    ) -> Tuple[str, List[str], Dict[str, Any]]:
        """
        Generate an answer to a question using the playbook.

        Args:
            question: The question to answer
            playbook: The current playbook content
            context: Additional context for the question
            reflection: Previous reflection content
            use_json_mode: Whether to use JSON mode
            call_id: Unique identifier for this call
            log_dir: Directory for logging (optional)

        Returns:
            Tuple of (full_response, bullet_ids_used, call_info)
        """
        # Format the prompt
        prompt = GENERATOR_PROMPT.format(playbook, reflection, question, context)

        start_time = time.time()

        # Prepare API call parameters
        kwargs = {
            "max_tokens": self.max_tokens,
            "temperature": 0.0,
        }

        if use_json_mode:
            kwargs["response_format"] = {"type": "json_object"}

        # Make LLM call using aisuite Client
        # Note: No max_turns or tools, so it uses normal path (not _tool_runner)
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[{"role": "user", "content": prompt}],
            **kwargs
        )

        response_time = time.time()
        total_time = response_time - start_time

        # Extract response content
        response_content = response.choices[0].message.content

        if response_content is None:
            raise Exception("API returned None content")

        # Build call info for logging
        call_info = {
            "role": "generator",
            "call_id": call_id,
            "model": self.model,
            "prompt": prompt,
            "response": response_content,
            "total_time": total_time,
            "prompt_length": len(prompt),
            "response_length": len(response_content),
            "prompt_num_tokens": response.usage.prompt_tokens if response.usage else None,
            "response_num_tokens": response.usage.completion_tokens if response.usage else None,
            "timestamp": datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:-3],
            "datetime": datetime.now().isoformat(),
        }

        # Log if log_dir provided
        if log_dir:
            from ..logger import log_llm_call
            log_llm_call(log_dir, call_info)

        # Extract bullet IDs
        bullet_ids = self._extract_bullet_ids(response_content, use_json_mode)

        return response_content, bullet_ids, call_info

    def _extract_bullet_ids(self, response: str, use_json_mode: bool) -> List[str]:
        """
        Extract bullet IDs from generator response.

        Args:
            response: The generator's response
            use_json_mode: Whether JSON mode was used

        Returns:
            List of bullet IDs
        """
        bullet_ids = []

        if use_json_mode:
            try:
                response_json = json.loads(response)
                bullet_ids = response_json.get("bullet_ids", [])
            except (json.JSONDecodeError, KeyError):
                # If parsing fails, try regex extraction
                bullet_ids = self._extract_bullet_ids_regex(response)
        else:
            bullet_ids = self._extract_bullet_ids_regex(response)

        return bullet_ids

    def _extract_bullet_ids_regex(self, text: str) -> List[str]:
        """
        Extract bullet IDs using regex pattern matching.

        Args:
            text: Text to extract bullet IDs from

        Returns:
            List of bullet IDs
        """
        # Pattern matches: [xxx-00001], [abc-00042], etc.
        pattern = r'\[([a-z]{3,}-\d{5})\]'
        matches = re.findall(pattern, text)
        return matches
