"""
Example usage of aisuiteplus for query-response workflow.
OpenAI is the default provider.
"""

from aisuiteplus import ACE
import os

# Example 1: Simple query-response without learning
def example_simple():
    """Simple query-response without playbook learning."""
    # You can set OPENAI_API_KEY environment variable instead
    ace = ACE(
        provider_configs={
            "openai": {"api_key": os.getenv("OPENAI_API_KEY", "your-openai-api-key")},
        },
        generator_model="openai:gpt-4o",
        enable_learning=False
    )

    result = ace.process_query(
        query="What is the revenue for Q1?",
        context="Company X reported $10M revenue in Q1..."
    )

    print(f"Answer: {result['response']}")
    print(f"Bullets used: {result['bullet_ids_used']}")


# Example 2: Query-response with learning
def example_with_learning():
    """Query-response with background playbook learning."""
    # Using OpenAI for all agents (can use different providers if installed)
    ace = ACE(
        provider_configs={
            "openai": {"api_key": os.getenv("OPENAI_API_KEY", "your-openai-api-key")},
        },
        generator_model="openai:gpt-4o",
        reflector_model="openai:gpt-4o",  # Can use different provider if installed
        curator_model="openai:gpt-4o",
        enable_learning=True,
        curator_frequency=5,  # Update playbook every 5 queries
        playbook_token_budget=80000,
        log_dir="./logs"
    )

    # Process query with learning
    result = ace.process_query_with_learning(
        query="Calculate the profit margin",
        context="Revenue: $10M, Costs: $7M",
        ground_truth="30%",  # Optional, for reflection
        update_playbook=True
    )

    print(f"Answer: {result['response']}")
    print(f"Playbook updated: {result['playbook_updated']}")

    # Process more queries - playbook will update in background
    for i in range(10):
        result = ace.process_query_with_learning(
            query=f"Question {i+1}",
            context="Some context...",
            update_playbook=True
        )
        print(f"Query {i+1}: {result['response']}")

    # Save the learned playbook
    ace.save_playbook("learned_playbook.txt")
    print("Playbook saved!")


# Example 3: Using existing playbook
def example_with_existing_playbook():
    """Use an existing playbook for query-response."""
    ace = ACE(
        provider_configs={
            "openai": {"api_key": os.getenv("OPENAI_API_KEY", "your-openai-api-key")},
        },
        generator_model="openai:gpt-4o",
        initial_playbook="""
## FORMULAS & CALCULATIONS
[calc-00001] helpful=5 harmful=0 :: Profit Margin = (Revenue - Costs) / Revenue * 100
[calc-00002] helpful=3 harmful=0 :: ROI = (Gain - Cost) / Cost * 100

## COMMON MISTAKES TO AVOID
[err-00003] helpful=2 harmful=0 :: Don't forget to convert percentages to decimals when calculating
        """,
        enable_learning=False
    )

    result = ace.process_query(
        query="What is the profit margin if revenue is $100 and costs are $70?",
        context="Financial calculation"
    )

    print(f"Answer: {result['response']}")
    print(f"Bullets used: {result['bullet_ids_used']}")


if __name__ == "__main__":
    print("Example 1: Simple query-response")
    # example_simple()

    print("\nExample 2: With learning")
    # example_with_learning()

    print("\nExample 3: With existing playbook")
    # example_with_existing_playbook()
