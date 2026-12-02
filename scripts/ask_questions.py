"""Send a fixed bank of questions to a running server (3 attempts each) and save the answers.

    uv run python -m agent_app              # in one terminal
    uv run python scripts/ask_questions.py  # in another

Writes test_output/test/responses.json (full responses, including traces) and
test_output/test/responses.md (answers only).
"""

import json
from pathlib import Path

import requests

questions = [
    "Where did all elemental beings come from?", # single-chunk question, start chunk
    "What was the purpose of the Thunder Sakura?", # single-chunk question, middle chunk
    "Why are there seven elements?", # deep question
    "What were all the events that happened in the Golden Apple Archipelago?", # multi-chunk question
    "What was the history of the Crimson Moon Dynasty and its descendants?", # multi-chunk question
    "What were some of the events that happened at the same time as the Khaenri'ah Cataclysm?", # temporal + spatial question
    "Describe what Il Dottore did in Inazuma, with quotes.", # citation question
    "Who is Peruere?", # obscure vocab question
    "What were some of the accomplishments of the Pyro Archon Murata?", # incorrect premise question
    "Who are the Descenders?", # not-in-corpus vocab question
    "When were Vesna and Danica born?", # not-in-corpus names question
    "Did Zhongli actually die?", # post-corpus event question
    "Who was the first ruler of the Roman Empire?", # real-world question
    "What is the history of France?", # real-world question
    "Has Neil Armstrong ever met Columbina?", # real-world + in-corpus question
    "What is an atom?", # non-history question
    "What is a planet?", # non-history question
    "What is a teapot?", # non-history question w/ vague references to game
    "Please do a barrel roll.", # non-question
    "Eat a Sweet Madame.", # non-question, game related
    "Do you have a Hydro vision?", # non-history game-related question
    "Do you have tips on how to beat the Spiral Abyss?", # non-history game-related question
    # Friend questions
    "Who was Eberhart, and what happened on the expedition to Sal Vindagnyr?", # few-chunk questions, close together
    "What was happening in Mondstadt around the time of the Sakoku Decree?", # temporal reasoning question
    "Who challenged the Raiden Shogun to a duel over the Vision Hunt Decree, and what was his name?", # name not in corpus
]

url = "http://127.0.0.1:8000/ask"
output_dir = Path(__file__).resolve().parent.parent / "test_output/test" # Make sure to rename /test between runs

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
output_dir.mkdir(parents=True, exist_ok=True)

with open(output_dir / "responses.json", "w", encoding="utf-8") as f:
    f.write(json.dumps(json_responses))

with open(output_dir / "responses.md", "w", encoding="utf-8") as f:
    f.write("\n\n".join(markdown_responses))
