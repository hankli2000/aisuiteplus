"""
ACE (Agent-Curator-Environment) System - Query-Response Version
Main orchestrator class for online query-response with optional playbook learning.

This module coordinates three agents:
- Generator: Produces answers using playbook knowledge
- Reflector: Analyzes outputs and tags bullets (optional, background)
- Curator: Updates the playbook based on feedback (optional, background)
"""

import os
import json
from typing import Dict, List, Tuple, Optional, Any
from threading import Thread
import queue

from .client import Client
from .core import Generator, Reflector, Curator, BulletpointAnalyzer
from .playbook_utils import (
    extract_playbook_bullets,
    update_bullet_counts,
    get_playbook_stats,
    get_next_global_id,
)
from aisuiteplus.utils import extract_answer, count_tokens


class ACE:
    """
    Main ACE system orchestrator for query-response workflow.

    Manages:
    1. Generator produces answers using playbook
    2. (Optional) Reflector analyzes answers and tags bullets
    3. (Optional) Curator updates playbook based on feedback
    """

    def __init__(
        self,
        provider_configs: dict,
        generator_model: str,
        reflector_model: Optional[str] = None,
        curator_model: Optional[str] = None,
        max_tokens: int = 4096,
        initial_playbook: Optional[str] = None,
        enable_learning: bool = False,
        curator_frequency: int = 10,
        playbook_token_budget: int = 80000,
        use_bulletpoint_analyzer: bool = False,
        bulletpoint_analyzer_threshold: float = 0.90,
        log_dir: Optional[str] = None
    ):
        """
        Initialize the ACE system.

        Args:
            provider_configs: Dictionary of provider configurations for aisuite
                Example: {"openai": {"api_key": "..."}, "anthropic": {"api_key": "..."}}
            generator_model: Model name in format 'provider:model' (e.g., 'openai:gpt-4o')
            reflector_model: Model name for reflector (optional, required if enable_learning=True)
            curator_model: Model name for curator (optional, required if enable_learning=True)
            max_tokens: Maximum tokens for LLM calls
            initial_playbook: Initial playbook content (optional)
            enable_learning: Whether to enable background playbook updates
            curator_frequency: Update playbook every N queries (if learning enabled)
            playbook_token_budget: Total token budget for playbook
            use_bulletpoint_analyzer: Whether to use bulletpoint analyzer for deduplication
            bulletpoint_analyzer_threshold: Similarity threshold for bulletpoint analyzer (0-1)
            log_dir: Directory for logging (optional)
        """
        # Initialize aisuite Client
        self.client = Client(provider_configs=provider_configs)

        # Validate learning requirements
        if enable_learning:
            if not reflector_model or not curator_model:
                raise ValueError(
                    "reflector_model and curator_model are required when enable_learning=True"
                )

        # Initialize the generator (always needed)
        self.generator = Generator(self.client, generator_model, max_tokens)

        # Initialize reflector and curator (only if learning enabled)
        self.enable_learning = enable_learning
        if enable_learning:
            self.reflector = Reflector(self.client, reflector_model, max_tokens)
            self.curator = Curator(self.client, curator_model, max_tokens)
        else:
            self.reflector = None
            self.curator = None

        # Initialize bulletpoint analyzer if requested
        self.use_bulletpoint_analyzer = use_bulletpoint_analyzer
        self.bulletpoint_analyzer_threshold = bulletpoint_analyzer_threshold

        if use_bulletpoint_analyzer and enable_learning:
            self.bulletpoint_analyzer = BulletpointAnalyzer(
                self.client,
                curator_model,
                max_tokens
            )
            print(f"✓ BulletpointAnalyzer initialized (threshold={bulletpoint_analyzer_threshold})")
        else:
            self.bulletpoint_analyzer = None

        # Store configuration
        self.max_tokens = max_tokens
        self.curator_frequency = curator_frequency
        self.playbook_token_budget = playbook_token_budget
        self.log_dir = log_dir

        # Initialize playbook
        if initial_playbook:
            self.playbook = initial_playbook
        else:
            self.playbook = self._initialize_empty_playbook()

        # Track query count and global bullet ID
        self.query_count = 0
        self.next_global_id = get_next_global_id(self.playbook) if self.playbook else 1

        # Background learning queue (for async updates)
        self.learning_queue = queue.Queue() if enable_learning else None
        self.learning_thread = None
        if enable_learning:
            self.learning_thread = Thread(target=self._background_learning_worker, daemon=True)
            self.learning_thread.start()

    def _initialize_empty_playbook(self) -> str:
        """Initialize an empty playbook with standard sections."""
        return """## STRATEGIES & INSIGHTS

## FORMULAS & CALCULATIONS

## CODE SNIPPETS & TEMPLATES

## COMMON MISTAKES TO AVOID

## PROBLEM-SOLVING HEURISTICS

## CONTEXT CLUES & INDICATORS

## OTHERS"""

    def process_query(
        self,
        query: str,
        context: str = "",
        use_playbook: bool = True,
        use_json_mode: bool = False,
        reflection: str = "(empty)"
    ) -> Dict[str, Any]:
        """
        Process a single query and return response.

        Args:
            query: The question/query to answer
            context: Additional context for the query (optional)
            use_playbook: Whether to use playbook in generation
            use_json_mode: Whether to use JSON mode for structured output
            reflection: Previous reflection content (usually "(empty)" for new queries)

        Returns:
            Dictionary with:
                - response: Generated answer
                - bullet_ids_used: List of playbook bullet IDs referenced
                - metadata: Additional information
        """
        self.query_count += 1
        call_id = f"query_{self.query_count}"

        # Use playbook if enabled
        playbook_to_use = self.playbook if use_playbook else ""

        # Generate response
        gen_response, bullet_ids, call_info = self.generator.generate(
            question=query,
            playbook=playbook_to_use,
            context=context,
            reflection=reflection,
            use_json_mode=use_json_mode,
            call_id=call_id,
            log_dir=self.log_dir
        )

        # Extract final answer
        final_answer = extract_answer(gen_response)

        return {
            "response": final_answer,
            "full_response": gen_response,
            "bullet_ids_used": bullet_ids,
            "metadata": {
                "query_count": self.query_count,
                "call_id": call_id,
                "call_info": call_info
            }
        }

    def process_query_with_learning(
        self,
        query: str,
        context: str = "",
        ground_truth: Optional[str] = None,
        update_playbook: bool = True,
        use_json_mode: bool = False
    ) -> Dict[str, Any]:
        """
        Process query and optionally update playbook based on feedback.
        Can be called asynchronously - playbook updates happen in background.

        Args:
            query: The question/query to answer
            context: Additional context for the query (optional)
            ground_truth: Ground truth answer for reflection (optional)
            update_playbook: Whether to update playbook in background
            use_json_mode: Whether to use JSON mode for structured output

        Returns:
            Dictionary with:
                - response: Generated answer
                - bullet_ids_used: List of playbook bullet IDs referenced
                - playbook_updated: Whether playbook update was queued
                - metadata: Additional information
        """
        if not self.enable_learning:
            raise ValueError("Learning is not enabled. Set enable_learning=True in __init__")

        # Process query normally
        result = self.process_query(
            query=query,
            context=context,
            use_playbook=True,
            use_json_mode=use_json_mode
        )

        # Queue learning task if requested
        playbook_updated = False
        if update_playbook:
            learning_task = {
                "query": query,
                "context": context,
                "ground_truth": ground_truth,
                "gen_response": result["full_response"],
                "predicted_answer": result["response"],
                "bullet_ids": result["bullet_ids_used"],
                "query_count": self.query_count,
                "use_json_mode": use_json_mode
            }
            self.learning_queue.put(learning_task)
            playbook_updated = True

        result["playbook_updated"] = playbook_updated
        return result

    def _background_learning_worker(self):
        """Background worker thread for processing learning tasks."""
        while True:
            try:
                task = self.learning_queue.get(timeout=1.0)
                self._process_learning_task(task)
                self.learning_queue.task_done()
            except queue.Empty:
                continue
            except Exception as e:
                print(f"Error in background learning worker: {e}")

    def _process_learning_task(self, task: Dict[str, Any]):
        """
        Process a single learning task: reflection and curation.

        Args:
            task: Dictionary containing query, response, and metadata
        """
        query = task["query"]
        context = task["context"]
        ground_truth = task.get("ground_truth")
        gen_response = task["gen_response"]
        predicted_answer = task["predicted_answer"]
        bullet_ids = task["bullet_ids"]
        query_count = task["query_count"]
        use_json_mode = task["use_json_mode"]

        # Determine if answer is correct (if ground truth provided)
        is_correct = None
        environment_feedback = "No feedback available"
        if ground_truth:
            # Simple string comparison - can be customized
            is_correct = predicted_answer.strip() == ground_truth.strip()
            environment_feedback = (
                "Predicted answer matches ground truth" if is_correct
                else "Predicted answer does not match ground truth"
            )

        # Get bullets used
        playbook_bullets = extract_playbook_bullets(self.playbook, bullet_ids)

        # Reflect on the response
        reflection_content, bullet_tags, _ = self.reflector.reflect(
            question=query,
            reasoning_trace=gen_response,
            predicted_answer=predicted_answer,
            ground_truth=ground_truth,
            environment_feedback=environment_feedback,
            bullets_used=playbook_bullets,
            use_ground_truth=ground_truth is not None,
            use_json_mode=use_json_mode,
            call_id=f"learn_query_{query_count}",
            log_dir=self.log_dir
        )

        # Update bullet counts
        if bullet_tags:
            self.playbook = update_bullet_counts(self.playbook, bullet_tags)

        # Curate playbook periodically
        if query_count % self.curator_frequency == 0:
            print(f"\n--- Running Curator at query {query_count} ---")

            stats = get_playbook_stats(self.playbook)

            self.playbook, self.next_global_id, operations, _ = self.curator.curate(
                current_playbook=self.playbook,
                recent_reflection=reflection_content,
                question_context=context,
                current_step=query_count,
                total_samples=None,  # Not applicable for online mode
                token_budget=self.playbook_token_budget,
                playbook_stats=stats,
                use_ground_truth=ground_truth is not None,
                use_json_mode=use_json_mode,
                call_id=f"learn_query_{query_count}",
                log_dir=self.log_dir,
                next_global_id=self.next_global_id
            )

            # Run bulletpoint analyzer if enabled
            if self.use_bulletpoint_analyzer and self.bulletpoint_analyzer:
                print(f"  Running BulletpointAnalyzer (threshold={self.bulletpoint_analyzer_threshold})...")
                self.playbook = self.bulletpoint_analyzer.analyze(
                    playbook=self.playbook,
                    threshold=self.bulletpoint_analyzer_threshold,
                    merge=True
                )

    def get_playbook(self) -> str:
        """Get the current playbook content."""
        return self.playbook

    def set_playbook(self, playbook: str):
        """Set/update the playbook content."""
        self.playbook = playbook
        self.next_global_id = get_next_global_id(self.playbook)

    def save_playbook(self, filepath: str):
        """Save the current playbook to a file."""
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(self.playbook)

    def load_playbook(self, filepath: str):
        """Load a playbook from a file."""
        with open(filepath, 'r', encoding='utf-8') as f:
            self.playbook = f.read()
        self.next_global_id = get_next_global_id(self.playbook)
