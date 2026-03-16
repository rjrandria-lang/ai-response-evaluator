# AI Response Evaluator

A lightweight Python tool that evaluates AI-generated responses and scores
them on four quality dimensions: **correctness**, **reasoning quality**,
**clarity**, and **completeness**.  Each dimension is scored from 1–10 and
combined into a weighted final score that is easy to interpret.

---

## Table of Contents

1. [Project Description](#project-description)
2. [Project Structure](#project-structure)
3. [Installation](#installation)
4. [Usage](#usage)
   - [Single pair evaluation](#single-pair-evaluation)
   - [Batch evaluation from a file](#batch-evaluation-from-a-file)
   - [Save results to JSON](#save-results-to-json)
5. [Evaluation Logic](#evaluation-logic)
6. [Example Output](#example-output)
7. [Example Inputs](#example-inputs)

---

## Project Description

Modern AI assistants can produce fluent but incorrect, shallow, or incomplete
answers.  This tool provides a **fast, dependency-free heuristic evaluator**
that can be used to:

- Spot-check AI responses during development or testing.
- Build automated regression suites for prompt/response quality.
- Demonstrate evaluation thinking in portfolio or interview contexts.

The evaluator uses only the Python standard library, so there is nothing to
install beyond Python itself.

---

## Project Structure

```
ai-response-evaluator/
├── main.py              # CLI entry point
├── evaluator.py         # Evaluation engine (Evaluator class, EvaluationResult)
├── scoring.py           # Individual scoring functions + weighted aggregation
├── example_inputs.json  # Realistic prompt-response pairs for batch evaluation
├── requirements.txt     # Dependency list (empty – stdlib only)
└── README.md            # This file
```

---

## Installation

**Requirements:** Python 3.8 or later.

```bash
# 1. Clone or download the repository
git clone https://github.com/rjrandria-lang/ai-response-evaluator.git
cd ai-response-evaluator

# 2. (Optional) Create and activate a virtual environment
python -m venv .venv
source .venv/bin/activate   # On Windows: .venv\Scripts\activate

# 3. Install dependencies (none required beyond Python stdlib)
pip install -r requirements.txt
```

---

## Usage

### Single pair evaluation

Evaluate a prompt and an AI response provided directly on the command line:

```bash
python main.py \
  --prompt "What is the capital of France?" \
  --response "The capital of France is Paris."
```

### Batch evaluation from a file

Run all prompt–response pairs contained in a JSON file:

```bash
python main.py --file example_inputs.json
```

The JSON file must be a list of objects with `"prompt"` and `"response"` keys
(see [`example_inputs.json`](example_inputs.json) for the format).

### Save results to JSON

Persist the evaluation results for further analysis:

```bash
python main.py --file example_inputs.json --output results.json
```

---

## Evaluation Logic

The evaluator applies four independent scoring functions and then aggregates
them into a final score using a weighted sum.

| Criterion    | Weight | What is measured |
|-------------|--------|-----------------|
| Correctness  | 35 %   | How well the response answers the prompt; detected via keyword overlap and uncertainty phrases. |
| Reasoning    | 25 %   | Presence of logical connectives, step-by-step cues, and nuance markers. |
| Clarity      | 20 %   | Average sentence length and absence of run-on sentences. |
| Completeness | 20 %   | Response length relative to the question type; bonus for lists, examples, and numbers. |

### Scoring functions (in `scoring.py`)

- **`score_correctness(prompt, response)`** – Extracts meaningful keywords
  from the prompt (filtering stop words) and checks how many appear in the
  response.  Responses that admit ignorance receive a low score.

- **`score_reasoning(response)`** – Counts reasoning connectives
  ("because", "therefore", …), step markers ("first", "then", …), and nuance
  phrases ("however", "although", …) to estimate the depth of argumentation.

- **`score_clarity(response)`** – Splits the response into sentences and
  measures average word count per sentence.  Ideal responses score highest
  (10–20 words/sentence); very long or very short sentences are penalised.

- **`score_completeness(prompt, response)`** – Derives a base score from
  total word count and adds bonuses for structured content (bullet lists,
  explicit examples, numerical data).

- **`compute_final_score(scores)`** – Applies the weights from the table
  above and rounds to one decimal place.

### Explanation generation (in `evaluator.py`)

`Evaluator._build_explanation()` translates numeric scores into short
natural-language sentences for each criterion, then appends an overall
summary.  This gives evaluators a quick, human-readable narrative alongside
the numbers.

---

## Example Output

```
=======================================================
EVALUATION REPORT
=======================================================
Prompt   : What is the capital of France?
Response : The capital of France is Paris.
-------------------------------------------------------
Scores:
  Correctness     10/10  (weight: 35%)
  Reasoning        8/10  (weight: 25%)
  Clarity          9/10  (weight: 20%)
  Completeness     6/10  (weight: 20%)
-------------------------------------------------------
Final Score : 8.5/10
-------------------------------------------------------
Explanation : The response is highly accurate and directly addresses the
prompt. Reasoning is adequate, with some logical connectives present.
The response is clear and easy to understand. The response covers the
main points adequately. Overall this is a good response with room for
minor improvement.
=======================================================
```

---

## Example Inputs

[`example_inputs.json`](example_inputs.json) contains 10 realistic
prompt–response pairs covering:

- Geography and factual recall
- Science explanations (photosynthesis, water cycle, rainbows)
- Technology concepts (internet, machine learning)
- Mathematics (Pythagorean theorem)
- Programming (Python string reversal, list vs tuple)
- Current affairs (climate change)

These diverse examples exercise all four evaluation criteria and make the
tool easy to demo.
