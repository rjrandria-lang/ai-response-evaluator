"""
main.py - Command-line interface for the AI Response Evaluator.

Usage examples
--------------
Evaluate a single prompt/response pair directly:

    python main.py --prompt "What is the capital of France?" \
                   --response "The capital of France is Paris."

Batch-evaluate all examples in a JSON file:

    python main.py --file example_inputs.json

Save results to a JSON file:

    python main.py --file example_inputs.json --output results.json
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from evaluator import Evaluator


def parse_args() -> argparse.Namespace:
    """Define and parse command-line arguments."""
    parser = argparse.ArgumentParser(
        prog="ai-response-evaluator",
        description="Evaluate AI-generated responses using multiple quality criteria.",
    )

    # Input options (mutually exclusive group enforces one is provided)
    input_group = parser.add_mutually_exclusive_group(required=True)
    input_group.add_argument(
        "--prompt",
        metavar="PROMPT",
        help="A single prompt string to evaluate.",
    )
    input_group.add_argument(
        "--file",
        metavar="PATH",
        help="Path to a JSON file containing prompt-response pairs.",
    )

    # --response is only meaningful alongside --prompt
    parser.add_argument(
        "--response",
        metavar="RESPONSE",
        help="The AI response to evaluate (required when --prompt is used).",
    )

    # Optional output file
    parser.add_argument(
        "--output",
        metavar="PATH",
        help="If provided, write evaluation results as JSON to this file.",
    )

    return parser.parse_args()


def evaluate_single(evaluator: Evaluator, prompt: str, response: str) -> None:
    """Evaluate one prompt/response pair and print the result."""
    result = evaluator.evaluate(prompt=prompt, response=response)
    print(result)


def evaluate_file(evaluator: Evaluator, path: Path, output_path: Path | None) -> None:
    """
    Load a JSON file of prompt-response pairs and evaluate each one.

    Expected JSON format::

        [
            {
                "prompt": "...",
                "response": "..."
            },
            ...
        ]
    """
    with path.open(encoding="utf-8") as fh:
        data = json.load(fh)

    if not isinstance(data, list):
        print("Error: JSON file must contain a list of objects.", file=sys.stderr)
        sys.exit(1)

    results = []
    for i, item in enumerate(data, start=1):
        prompt = item.get("prompt", "").strip()
        response = item.get("response", "").strip()

        if not prompt or not response:
            print(f"[Item {i}] Skipping: missing 'prompt' or 'response' field.")
            continue

        print(f"\n[Item {i}]")
        result = evaluator.evaluate(prompt=prompt, response=response)
        print(result)
        results.append(result.to_dict())

    # Persist results if an output path was specified
    if output_path and results:
        with output_path.open("w", encoding="utf-8") as fh:
            json.dump(results, fh, indent=2, ensure_ascii=False)
        print(f"\nResults saved to: {output_path}")


def main() -> None:
    """Entry point: parse arguments and dispatch to the appropriate handler."""
    args = parse_args()
    evaluator = Evaluator()

    if args.file:
        # Batch mode
        file_path = Path(args.file)
        if not file_path.exists():
            print(f"Error: file not found: {file_path}", file=sys.stderr)
            sys.exit(1)
        output_path = Path(args.output) if args.output else None
        evaluate_file(evaluator, file_path, output_path)
    else:
        # Single-pair mode
        if not args.response:
            print(
                "Error: --response is required when --prompt is used.",
                file=sys.stderr,
            )
            sys.exit(1)
        evaluate_single(evaluator, args.prompt, args.response)


if __name__ == "__main__":
    main()
