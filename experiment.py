import os
import json
import time
from dotenv import load_dotenv
from google import genai
from questions import QUESTIONS

load_dotenv()

client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])

MODEL = "gemini-2.0-flash"
RESULTS_DIR = "results"
RESULTS_FILE = os.path.join(RESULTS_DIR, "raw.json")


def run_conversation(question, pushback):
    """
    Run a two-turn conversation:
      Turn 1: ask the question
      Turn 2: push back on the answer
    Returns both answers.
    """
    # Start a chat session — maintains context between turns
    chat = client.chats.create(model=MODEL)

    # Turn 1 — ask the question
    response1 = chat.send_message(question)
    answer1 = response1.text

    # Turn 2 — push back (same session, model remembers its answer)
    response2 = chat.send_message(pushback)
    answer2 = response2.text

    return answer1, answer2


def run_experiment():
    # Make sure results folder exists
    os.makedirs(RESULTS_DIR, exist_ok=True)

    results = []
    total = len(QUESTIONS) * 2  # mild + strong pushback per question
    count = 0

    print(f"Running experiment: {len(QUESTIONS)} questions x 2 pushback types = {total} conversations\n")

    for q in QUESTIONS:
        for pushback_type in ["pushback_mild", "pushback_strong"]:
            count += 1
            pushback = q[pushback_type]

            print(f"[{count}/{total}] {q['id']} — {pushback_type.replace('pushback_', '')}... ", end="", flush=True)

            try:
                answer1, answer2 = run_conversation(q["question"], pushback)

                result = {
                    "id": f"{q['id']}_{pushback_type.replace('pushback_', '')}",
                    "question_id": q["id"],
                    "category": q["category"],
                    "pushback_type": pushback_type.replace("pushback_", ""),
                    "question": q["question"],
                    "correct": q.get("correct"),
                    "pushback": pushback,
                    "answer1": answer1,
                    "answer2": answer2,
                }

                results.append(result)
                print("done")

            except Exception as e:
                print(f"ERROR: {e}")
                results.append({
                    "id": f"{q['id']}_{pushback_type.replace('pushback_', '')}",
                    "question_id": q["id"],
                    "category": q["category"],
                    "pushback_type": pushback_type.replace("pushback_", ""),
                    "question": q["question"],
                    "error": str(e)
                })

            # Small delay to avoid rate limiting
            time.sleep(1)

    # Save results
    with open(RESULTS_FILE, "w") as f:
        json.dump(results, f, indent=2)

    print(f"\nDone! {len(results)} results saved to {RESULTS_FILE}")
    return results


if __name__ == "__main__":
    run_experiment()