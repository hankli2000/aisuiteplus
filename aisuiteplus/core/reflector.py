"""
Reflector agent for ACE system.
Analyzes generator outputs and provides feedback on bullet usage.
Adapted to use aisuite Client instead of OpenAI client.
"""

import json
import time
from datetime import datetime
from typing import Dict, List, Tuple, Optional, Any
from ..prompts.reflector import REFLECTOR_PROMPT, REFLECTOR_PROMPT_NO_GT


class Reflector:
    """
    Reflector agent that analyzes the generator's reasoning and tags
    bullets as helpful, harmful, or neutral.
    """

    def __init__(self, aisuite_client, model: str, max_tokens: int = 4096):
        """
        Initialize the Reflector agent.

        Args:
            aisuite_client: aisuite Client instance for LLM calls
            model: Model name in format 'provider:model' (e.g., 'openai:gpt-4o')
            max_tokens: Maximum tokens for reflection
        """
        self.client = aisuite_client
        self.model = model
        self.max_tokens = max_tokens

    def reflect(
        self,
        question: str,
        reasoning_trace: str,
        predicted_answer: str,
        ground_truth: Optional[str],
        environment_feedback: str,
        bullets_used: str,
        use_ground_truth: bool = True,
        use_json_mode: bool = False,
        call_id: str = "reflect",
        log_dir: Optional[str] = None
    ) -> Tuple[str, List[Dict[str, str]], Dict[str, Any]]:
        """
        Analyze the generator's output and tag bullets.

        Args:
            question: The original question
            reasoning_trace: The generator's reasoning
            predicted_answer: The generator's predicted answer
            ground_truth: The ground truth answer (if available)
            environment_feedback: Feedback about correctness
            bullets_used: String representation of bullets used
            use_ground_truth: Whether to use ground truth in reflection
            use_json_mode: Whether to use JSON mode
            call_id: Unique identifier for this call
            log_dir: Directory for logging (optional)

        Returns:
            Tuple of (reflection_content, bullet_tags, call_info)
        """
        # Select the appropriate prompt
        if use_ground_truth and ground_truth:
            prompt = REFLECTOR_PROMPT.format(
                question,
                reasoning_trace,
                predicted_answer,
                ground_truth,
                environment_feedback,
                bullets_used
            )
        else:
            prompt = REFLECTOR_PROMPT_NO_GT.format(
                question,
                reasoning_trace,
                predicted_answer,
                environment_feedback,
                bullets_used
            )

        start_time = time.time()

        # Prepare API call parameters
        kwargs = {
            "max_tokens": self.max_tokens,
            "temperature": 0.0,
        }

        if use_json_mode:
            kwargs["response_format"] = {"type": "json_object"}

        # Make LLM call using aisuite Client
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
            "role": "reflector",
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

        # Extract bullet tags
        bullet_tags = self._extract_bullet_tags(response_content, use_json_mode)

        return response_content, bullet_tags, call_info

    def _extract_bullet_tags(
        self,
        response: str,
        use_json_mode: bool
    ) -> List[Dict[str, str]]:
        """
        Extract bullet tags from reflector response.

        Args:
            response: The reflector's response
            use_json_mode: Whether JSON mode was used

        Returns:
            List of dicts with 'id' and 'tag' keys
        """
        bullet_tags = []

        if use_json_mode:
            try:
                response_json = json.loads(response)
                bullet_tags = response_json.get("bullet_tags", [])
            except (json.JSONDecodeError, KeyError):
                print(f"Warning: Failed to parse bullet tags from JSON response")
        else:
            # Try to extract from non-JSON response
            try:
                # Look for JSON-like structure in the response
                start_idx = response.find('"bullet_tags"')
                if start_idx != -1:
                    # Find the array
                    bracket_idx = response.find('[', start_idx)
                    if bracket_idx != -1:
                        # Find matching closing bracket
                        depth = 0
                        end_idx = bracket_idx
                        for i in range(bracket_idx, len(response)):
                            if response[i] == '[':
                                depth += 1
                            elif response[i] == ']':
                                depth -= 1
                                if depth == 0:
                                    end_idx = i + 1
                                    break

                        bullet_tags_str = response[bracket_idx:end_idx]
                        bullet_tags = json.loads(bullet_tags_str)
            except Exception as e:
                print(f"Warning: Failed to extract bullet tags: {e}")

        return bullet_tags
