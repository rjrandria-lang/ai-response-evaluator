"""
evaluator.py - Core evaluation engine for AI-generated responses.

The Evaluator class ties together the individual scoring functions from
scoring.py and produces a structured EvaluationResult that includes per-
criterion scores, a weighted final score, and a human-readable explanation.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List

from scoring import (
    CRITERION_WEIGHTS,
    compute_final_score,
    score_clarity,
    score_completeness,
    score_correctness,
    score_reasoning,
)


@dataclass
class EvaluationResult:
    """
    Holds the outcome of a single evaluation run.

    Attributes:
        prompt:       The original user prompt.
        response:     The AI response being evaluated.
        scores:       Per-criterion integer scores (1–10).
        final_score:  Weighted aggregate score (1.0–10.0).
        explanation:  Human-readable summary of the evaluation.
    """

    prompt: str
    response: str
    scores: Dict[str, int] = field(default_factory=dict)
    final_score: float = 0.0
    explanation: str = ""

    # ------------------------------------------------------------------
    # Display helpers
    # ------------------------------------------------------------------

    def __str__(self) -> str:
        """Return a formatted, human-readable evaluation report."""
        lines = [
            "=" * 55,
            "EVALUATION REPORT",
            "=" * 55,
            f"Prompt   : {self.prompt}",
            f"Response : {self.response}",
            "-" * 55,
            "Scores:",
        ]
        criterion_labels = {
            "correctness": "Correctness",
            "reasoning": "Reasoning",
            "clarity": "Clarity",
            "completeness": "Completeness",
        }
        for criterion, label in criterion_labels.items():
            score = self.scores.get(criterion, "N/A")
            weight_pct = int(CRITERION_WEIGHTS.get(criterion, 0) * 100)
            lines.append(f"  {label:<15} {score}/10  (weight: {weight_pct}%)")
        lines += [
            "-" * 55,
            f"Final Score : {self.final_score}/10",
            "-" * 55,
            f"Explanation : {self.explanation}",
            "=" * 55,
        ]
        return "\n".join(lines)

    def to_dict(self) -> dict:
        """Serialise the result to a plain dictionary (JSON-friendly)."""
        return {
            "prompt": self.prompt,
            "response": self.response,
            "scores": self.scores,
            "final_score": self.final_score,
            "explanation": self.explanation,
        }


class Evaluator:
    """
    Evaluates AI-generated responses against a prompt.

    Usage::

        evaluator = Evaluator()
        result = evaluator.evaluate(
            prompt="What is the capital of France?",
            response="The capital of France is Paris.",
        )
        print(result)
    """

    def evaluate(self, prompt: str, response: str) -> EvaluationResult:
        """
        Run all scoring functions and assemble an EvaluationResult.

        Args:
            prompt:   The question or instruction given to the AI.
            response: The AI's generated answer.

        Returns:
            EvaluationResult populated with per-criterion scores,
            a weighted final score, and an explanation.
        """
        if not prompt.strip():
            raise ValueError("prompt must not be empty.")
        if not response.strip():
            raise ValueError("response must not be empty.")

        # ------------------------------------------------------------------
        # Run individual scoring functions
        # ------------------------------------------------------------------
        scores: Dict[str, int] = {
            "correctness": score_correctness(prompt, response),
            "reasoning": score_reasoning(response),
            "clarity": score_clarity(response),
            "completeness": score_completeness(prompt, response),
        }

        # ------------------------------------------------------------------
        # Aggregate into a single final score
        # ------------------------------------------------------------------
        final = compute_final_score(scores)

        # ------------------------------------------------------------------
        # Generate a natural-language explanation
        # ------------------------------------------------------------------
        explanation = self._build_explanation(scores, final)

        return EvaluationResult(
            prompt=prompt,
            response=response,
            scores=scores,
            final_score=final,
            explanation=explanation,
        )

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _build_explanation(scores: Dict[str, int], final_score: float) -> str:
        """
        Produce a short natural-language summary based on the scores.

        The explanation calls out the strongest and weakest dimensions
        so the reader quickly understands where the response excels or
        needs improvement.
        """
        parts: List[str] = []

        # -- Correctness feedback ------------------------------------------
        c = scores.get("correctness", 0)
        if c >= 9:
            parts.append("The response is highly accurate and directly addresses the prompt.")
        elif c >= 7:
            parts.append("The response is mostly accurate but may miss minor details.")
        elif c >= 5:
            parts.append("The response is partially correct; some key information is missing or inaccurate.")
        else:
            parts.append("The response appears incorrect or fails to address the prompt.")

        # -- Reasoning feedback --------------------------------------------
        r = scores.get("reasoning", 0)
        if r >= 9:
            parts.append("Reasoning is thorough and well-structured.")
        elif r >= 7:
            parts.append("Reasoning is adequate, with some logical connectives present.")
        elif r >= 5:
            parts.append("Reasoning could be improved with more explicit justification.")
        else:
            parts.append("Little or no reasoning is demonstrated.")

        # -- Clarity feedback ----------------------------------------------
        cl = scores.get("clarity", 0)
        if cl >= 9:
            parts.append("The response is clear and easy to understand.")
        elif cl >= 7:
            parts.append("The response is reasonably clear.")
        elif cl >= 5:
            parts.append("Clarity could be improved; some sentences are overly complex.")
        else:
            parts.append("The response is difficult to understand due to poor structure or length.")

        # -- Completeness feedback -----------------------------------------
        co = scores.get("completeness", 0)
        if co >= 9:
            parts.append("The response thoroughly covers the topic.")
        elif co >= 7:
            parts.append("The response covers the main points adequately.")
        elif co >= 5:
            parts.append("The response is incomplete and could benefit from more detail.")
        else:
            parts.append("The response is too brief or leaves key aspects unaddressed.")

        # -- Overall summary -----------------------------------------------
        if final_score >= 9:
            parts.append("Overall this is an excellent response.")
        elif final_score >= 7:
            parts.append("Overall this is a good response with room for minor improvement.")
        elif final_score >= 5:
            parts.append("Overall this response is adequate but has notable weaknesses.")
        else:
            parts.append("Overall this response needs significant improvement.")

        return " ".join(parts)
