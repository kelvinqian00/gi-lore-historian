"""Send a fixed bank of questions to a running server (3 attempts each) and save the answers.

    uv run python -m agent_app              # in one terminal
    uv run python scripts/ask_questions.py  # in another

Writes test_output/responses.json (full responses, including traces) and
test_output/responses.md (answers only).
"""

import json
from pathlib import Path

import requests

questions = [
    "Where did all elemental beings come from?",
    "Who was Eberhart, and what happened on the expedition to Sal Vindagnyr?",
    "What were all the events that happened in the Golden Apple Archipelago?",
    "What was happening in Mondstadt around the time of the Sakoku Decree?",
    "Why are there seven elements?",
    "Who is Peruere?",
    "Who are the Descenders?",
    "Did Zhongli actually die?",
    "Who challenged the Raiden Shogun to a duel over the Vision Hunt Decree, and what was his name?",
    "Who was the first ruler of the Roman Empire?",
    "Has Neil Armstrong ever met Columbina?",
    "What is an atom?",
    "Please do a barrel roll.",
    "Do you have a Hydro vision?",
    "Do you have tips on how to beat the Spiral Abyss?"
]

url = "http://127.0.0.1:8000/ask"
output_dir = Path(__file__).resolve().parent.parent / "test_output"

json_responses = []
markdown_responses = []
for q in questions:
    print("Asking question:", q)
    markdown_str = f"## {q} "
    for i in range(3):
        print(f"Attempt {i+1}...")
        response = requests.post(url, json={"question": q}).json()
        json_responses.append(response)
        markdown_str += f"\n\n### Attempt {i+1}:\n{response['answer']}\n"
    markdown_responses.append(markdown_str)

print("Saving output to files!")
output_dir.mkdir(exist_ok=True)

with open(output_dir / "responses.json", "w", encoding="utf-8") as f:
    f.write(json.dumps(json_responses))

with open(output_dir / "responses.md", "w", encoding="utf-8") as f:
    f.write("\n\n".join(markdown_responses))
