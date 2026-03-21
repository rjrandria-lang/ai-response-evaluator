"""
scoring.py - Scoring algorithms for AI response evaluation.

This module provides individual scoring functions for each evaluation
criterion (correctness, reasoning, clarity, completeness) as well as a
weighted aggregation function that produces the final score.
"""

from __future__ import annotations

import re
from typing import Dict, FrozenSet


# ---------------------------------------------------------------------------
# Criterion weights used when computing the final score.
# They must sum to 1.0.
# ---------------------------------------------------------------------------
CRITERION_WEIGHTS: Dict[str, float] = {
    "correctness": 0.35,
    "reasoning": 0.25,
    "clarity": 0.20,
    "completeness": 0.20,
}

# Common English words that are excluded when extracting keywords from prompts.
_STOP_WORDS: FrozenSet[str] = frozenset({
    "what", "is", "the", "a", "an", "of", "in", "to", "how", "why",
    "when", "where", "who", "which", "are", "was", "were", "be", "been",
})


def score_correctness(prompt: str, response: str) -> int:
    """
    Estimate the correctness of a response relative to its prompt.

    Heuristic rules applied (in order of severity):
    - A very short response (<10 chars) to a non-trivial prompt is penalised.
    - If the response explicitly says it does not know / cannot answer, a low
      score is returned.
    - Responses that echo key terms from the prompt score higher (the
      assumption is that the model addressed the question).
    - A baseline score is adjusted upward for longer, relevant responses.

    Returns:
        int in [1, 10]
    """
    response_lower = response.lower().strip()
    prompt_lower = prompt.lower().strip()

    # Penalise responses that admit inability to answer
    uncertainty_phrases = [
        "i don't know",
        "i do not know",
        "i'm not sure",
        "i am not sure",
        "cannot answer",
        "not able to answer",
        "no information",
    ]
    for phrase in uncertainty_phrases:
        if phrase in response_lower:
            return 3

    # Very short response
    if len(response.strip()) < 10:
        return 2

    # Extract meaningful words from the prompt (remove stop words)
    prompt_keywords = [
        w for w in re.findall(r"\b\w+\b", prompt_lower)
        if w not in _STOP_WORDS and len(w) > 2
    ]

    # Count how many prompt keywords appear in the response
    matched = sum(1 for kw in prompt_keywords if kw in response_lower)
    total = max(len(prompt_keywords), 1)
    keyword_ratio = matched / total

    # Map keyword ratio to a score in [5, 10]
    raw = 5 + round(keyword_ratio * 5)
    return max(1, min(10, raw))


def score_reasoning(response: str) -> int:
    """
    Evaluate the reasoning quality of a response.

    Indicators of good reasoning:
    - Use of logical connectives ("because", "therefore", "since", …)
    - Presence of step-by-step cues ("first", "then", "finally", "step", …)
    - Hedging / nuance phrases ("however", "although", "on the other hand", …)
    - Sufficient length to develop an argument

    Returns:
        int in [1, 10]
    """
    response_lower = response.lower()

    reasoning_signals = [
        "because", "therefore", "since", "as a result", "due to",
        "thus", "hence", "consequently", "for this reason",
    ]
    step_signals = [
        "first", "second", "third", "then", "next", "finally",
        "step 1", "step 2", "step 3", "lastly",
    ]
    nuance_signals = [
        "however", "although", "nevertheless", "on the other hand",
        "in contrast", "whereas", "yet", "despite",
    ]

    score = 4  # baseline

    # Reward reasoning connectives
    reasoning_count = sum(1 for s in reasoning_signals if s in response_lower)
    score += min(reasoning_count, 2)

    # Reward step-by-step structure
    step_count = sum(1 for s in step_signals if s in response_lower)
    score += min(step_count, 2)

    # Reward nuance
    nuance_count = sum(1 for s in nuance_signals if s in response_lower)
    score += min(nuance_count, 1)

    # Penalise very short responses
    word_count = len(response.split())
    if word_count < 5:
        score -= 3
    elif word_count < 15:
        score -= 1

    return max(1, min(10, score))


def score_clarity(response: str) -> int:
    """
    Evaluate the clarity of a response.

    Clarity is approximated by:
    - Average sentence length (shorter sentences tend to be clearer)
    - Absence of overly complex / run-on sentences
    - Response is not a single, very long sentence

    Returns:
        int in [1, 10]
    """
    # Split into sentences using punctuation
    sentences = [s.strip() for s in re.split(r"[.!?]+", response) if s.strip()]

    if not sentences:
        return 1

    word_counts = [len(s.split()) for s in sentences]
    avg_words = sum(word_counts) / len(word_counts)
    max_words = max(word_counts)

    # Ideal average sentence length is 10-20 words
    if avg_words <= 5:
        length_score = 6  # too terse
    elif avg_words <= 20:
        length_score = 10  # ideal
    elif avg_words <= 30:
        length_score = 8
    elif avg_words <= 40:
        length_score = 6
    else:
        length_score = 4  # very long sentences reduce clarity

    # Penalise if any single sentence is extremely long
    if max_words > 60:
        length_score -= 2

    return max(1, min(10, length_score))


def score_completeness(prompt: str, response: str) -> int:
    """
    Evaluate how completely the response addresses the prompt.

    Heuristics:
    - Longer responses are generally more complete (up to a point).
    - Responses to question prompts should not be a single word/phrase.
    - Responses that contain numbers, lists, or examples tend to be
      more thorough.

    Returns:
        int in [1, 10]
    """
    response_stripped = response.strip()
    word_count = len(response_stripped.split())

    # Check whether the prompt is a question
    is_question = prompt.strip().endswith("?")

    # Very short response to a question
    if is_question and word_count < 5:
        return 3

    # Base score derived from word count
    if word_count < 10:
        base = 4
    elif word_count < 30:
        base = 6
    elif word_count < 80:
        base = 8
    elif word_count < 200:
        base = 9
    else:
        base = 10

    # Bonus for structured or enriched content
    has_list = bool(re.search(r"(\n\s*[-*•]|\d+[\.\)])", response))
    has_example = any(kw in response.lower() for kw in ["example", "for instance", "such as", "e.g."])
    has_numbers = bool(re.search(r"\b\d+\b", response))

    bonus = sum([has_list, has_example, has_numbers])
    return max(1, min(10, base + bonus))


def compute_final_score(scores: Dict[str, int]) -> float:
    """
    Compute a weighted final score from individual criterion scores.

    Args:
        scores: Mapping of criterion name → score (int 1-10).

    Returns:
        float rounded to one decimal place, in [1.0, 10.0].
    """
    weighted_sum = sum(
        scores.get(criterion, 0) * weight
        for criterion, weight in CRITERION_WEIGHTS.items()
    )
    return round(max(1.0, min(10.0, weighted_sum)), 1)
