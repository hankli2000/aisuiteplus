# aisuiteplus

Enhanced framework combining **aisuite** (provider abstraction), **ACE** (playbook learning), and future **dynamic-cheatsheet** (adaptive memory) capabilities.

## Credits

This project combines code from two excellent open-source projects:

- **[aisuite](https://github.com/andrewyng/aisuite)** - Unified API for multiple LLM providers (MIT License, Copyright (c) 2024 Andrew Ng)
- **[ACE](https://github.com/ace-agent/ace)** - Agentic Context Engineering framework (Apache License 2.0, Copyright (c) 2025 ACE authors)

See [CREDITS.md](CREDITS.md) for detailed attribution and license information.

## Overview

This project combines:
- **aisuite**: Unified API for multiple LLM providers (OpenAI, Anthropic, Google, etc.)
- **ACE**: Agent-Curator-Environment workflow for playbook-based learning

The result is a **query-response system** that:
- Uses aisuite's provider abstraction for flexible LLM access
- Implements ACE's Generator → Reflector → Curator workflow
- Supports optional background playbook learning
- Designed for online query-response (not batch training)

## Key Features

- **Provider Flexibility**: Use any aisuite-supported provider (OpenAI, Anthropic, Google, etc.)
- **Query-Response Workflow**: Simple `process_query()` interface
- **Optional Learning**: Background playbook updates via Reflector/Curator
- **Playbook Management**: Evolve context incrementally through delta updates

## Installation

Since the aisuite code has been copied into this project, you **don't need to install `aisuite`** as a package.

### Quick Install (OpenAI as default)

```bash
pip install -r requirements.txt
```

This installs:
- Core dependencies (pydantic, docstring-parser, httpx)
- OpenAI SDK (default provider)
- tiktoken (for token counting, has fallback if not installed)

### Adding Other Providers (Optional)

If you want to use other providers, install their SDKs:

```bash
# For Anthropic
pip install anthropic

# For Google
pip install vertexai google-cloud-speech

# For other providers, see their respective SDKs
```

**Note**: The `count_tokens()` function in `utils.py` has a fallback if `tiktoken` is not installed, so it's optional.

## Quick Start

### Simple Query-Response

```python
from aisuiteplus import ACE

# OpenAI is the default provider
ace = ACE(
    provider_configs={
        "openai": {"api_key": "your-api-key"},  # Or set OPENAI_API_KEY env var
    },
    generator_model="openai:gpt-4o",
    enable_learning=False
)

result = ace.process_query(
    query="What is the revenue for Q1?",
    context="Company X reported $10M revenue in Q1..."
)

print(result["response"])
```

### With Learning

```python
ace = ACE(
    provider_configs={
        "openai": {"api_key": "your-api-key"},
        "anthropic": {"api_key": "your-api-key"},
    },
    generator_model="openai:gpt-4o",
    reflector_model="anthropic:claude-3-5-sonnet-20240620",
    curator_model="openai:gpt-4o",
    enable_learning=True,
    curator_frequency=5,  # Update playbook every 5 queries
    playbook_token_budget=80000
)

# Process query with learning
result = ace.process_query_with_learning(
    query="Calculate the profit margin",
    context="Revenue: $10M, Costs: $7M",
    ground_truth="30%",  # Optional, for reflection
    update_playbook=True
)

# Playbook updates happen in background
print(result["response"])
print(f"Playbook updated: {result['playbook_updated']}")

# Save learned playbook
ace.save_playbook("learned_playbook.txt")
```

## Architecture

### Components

1. **Generator**: Produces answers using playbook knowledge
2. **Reflector**: Analyzes outputs and tags bullets (optional, background)
3. **Curator**: Updates playbook based on feedback (optional, background)

### Workflow

```
Query → Generator (uses playbook) → Response (returned immediately)
                ↓
         (Background thread, if learning enabled)
                ↓
         Reflector → Curator → Playbook updated
```

## API Reference

### `ACE.__init__()`

```python
ACE(
    provider_configs: dict,           # Provider configurations for aisuite
    generator_model: str,              # Model in format 'provider:model'
    reflector_model: Optional[str],   # Required if enable_learning=True
    curator_model: Optional[str],      # Required if enable_learning=True
    max_tokens: int = 4096,
    initial_playbook: Optional[str] = None,
    enable_learning: bool = False,
    curator_frequency: int = 10,      # Update every N queries
    playbook_token_budget: int = 80000,
    use_bulletpoint_analyzer: bool = False,
    bulletpoint_analyzer_threshold: float = 0.90,
    log_dir: Optional[str] = None
)
```

### `process_query()`

Process a single query and return response.

```python
result = ace.process_query(
    query: str,
    context: str = "",
    use_playbook: bool = True,
    use_json_mode: bool = False,
    reflection: str = "(empty)"
)
```

Returns:
- `response`: Generated answer
- `full_response`: Complete LLM response
- `bullet_ids_used`: List of playbook bullet IDs referenced
- `metadata`: Additional information

### `process_query_with_learning()`

Process query and optionally update playbook in background.

```python
result = ace.process_query_with_learning(
    query: str,
    context: str = "",
    ground_truth: Optional[str] = None,
    update_playbook: bool = True,
    use_json_mode: bool = False
)
```

Returns same as `process_query()` plus:
- `playbook_updated`: Whether playbook update was queued

## Playbook Format

Playbooks use a structured format:

```
## STRATEGIES & INSIGHTS
[str-00001] helpful=5 harmful=0 :: Always verify data types before processing
[str-00002] helpful=3 harmful=1 :: Consider edge cases in financial data

## FORMULAS & CALCULATIONS
[calc-00003] helpful=8 harmful=0 :: NPV = Σ(Cash Flow / (1+r)^t)
```

Each bullet has:
- **ID**: `[section_slug-00000]` for tracking
- **Counts**: `helpful=X harmful=Y` updated by Reflector
- **Content**: `:: actual advice or strategy`

## Compatibility with aisuite

The `_tool_runner` method in aisuite's Client is **fully compatible** with ACE workflow:

- ACE agents call `client.chat.completions.create()` **without** `max_turns` or `tools`
- This uses the normal single-call path (not `_tool_runner`)
- No conflicts or interference

If you want to add tool calling to Generator in the future, you can pass `tools` and `max_turns` parameters, and `_tool_runner` will handle it automatically.

## Examples

See `example_usage.py` for complete examples.

## License

This project is licensed under the MIT License. See [LICENSE](LICENSE) for details.

This project combines code from:
- **aisuite**: MIT License (Copyright (c) 2024 Andrew Ng)
- **ACE**: Apache License 2.0 (Copyright (c) 2025 ACE authors)

Both original projects' licenses are preserved. See [CREDITS.md](CREDITS.md) for detailed attribution.

## Contributing

This is a combined framework. For contributions:
- Provider support: Follow aisuite's provider extension pattern
- Workflow improvements: Follow ACE's agent design patterns
