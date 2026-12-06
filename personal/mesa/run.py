from typing import Any, Dict, List, Tuple
from pathlib import Path
import argparse
import json
import sys
import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from lib.datagen.utils import make_openrouter_pi
from personal.mesa.model import OpinionModel
from scipy.spatial.distance import pdist, squareform

def parse_questions(path: Path) -> List[Dict[str, Any]]:
  """Load question IDs, text, and any choices or answers from a JSONL file.
  
  Args:
      path (Path): Path to the JSONL file containing questions.
  Returns:
      List[Dict[str, Any]]: A list of dictionaries, each containing question data.
  """
  questions = []
  with path.open(encoding="utf-8") as file:
    for line in file:
      if not line.strip():
        continue

      row = json.loads(line)
      question = {"qid": row["qid"], "question": row["question"]}
      for field in ("choices", "answer", "correct_answer"):
        if row.get(field) is not None:
          question[field] = row[field]
      questions.append(question)

  return questions

def parse_personas(path : Path) -> List[str]:
  """Load personas from a JSON file
  
  Args:
      path (Path):"""
  with open(path) as f:
    data = json.load(f)
  personas = [d["persona"] if isinstance(d, dict) else d for d in data]
  return personas

def parse_embeddings(path : Path) -> List[List[float]]:
  """Load 10 pca embeddings from a JSON file
  
  Args:
      path (Path):"""
  with open(path) as f:
    data = json.load(f)
  embeddings = [d["embedding_pca10"] if isinstance(d, dict) else d for d in data]
  return embeddings

def make_interaction_matrix(embeddings: List[List[float]]) -> np.ndarray:
  """Builds an interaction matrix based on 10 pca embeddings
  
  Args:
    embeddings (List[List[float]]):"""
  metric = 'cosine'
  X = np.array(embeddings)
  distance = pdist(X, metric=metric)
  similarity = 1 - distance
  discrete_similarity = np.where(
      similarity < -1/3, -1,
      np.where(similarity > 1/3, 1, 0)
  )
  return squareform(discrete_similarity)

def main() -> None:
  parser = argparse.ArgumentParser()
  parser.add_argument("--mode", choices=("subjective", "objective"),
          default="subjective",
          help="subjective -> AGREE/DISAGREE; objective -> answer A/B.")
  parser.add_argument("--model", default="nvidia/nemotron-3-ultra-550b-a55b:free")
  parser.add_argument("--temperature", default="0.2")
  parser.add_argument("--iterations", type=int, default="6")
  args = parser.parse_args()

  data_dir = REPO_ROOT / "data" / ("subj" if args.mode == "subjective" else "obj")
  personas = parse_personas(data_dir / "personas.json")
  embeddings = parse_embeddings(data_dir / "personas.json")

  # obj_question = """ If Ella rolls a standard six-sided die until she rolls 
  # the same number on consecutive rolls, what is the probability that 
  # her 10th roll is her last roll? Express your answer as a decimal to the 
  # nearest thousandth. """
  # obj_choices = {
  #   "A": ".058",
  #   "B": ".039",
  # }

  if(args.mode == "subjective"):
    queries = parse_questions(data_dir / "train.jsonl")
  else:
    queries = parse_questions(data_dir / "train.jsonl")

  J = make_interaction_matrix(embeddings)

  pi = make_openrouter_pi(
    model=args.model,
    temperature=args.temperature,
    max_output_tokens=2048,
    extra_body={
      "reasoning": {
        "effort": "none",
        "max_tokens": 64,
        "exclude": False,
      },
      ## "only for nvidia models"
      # "provider": {
      #   "options": {
      #     "chat_template_kwargs": {
      #       "enable_thinking": False
      #     } 
      #   }
      # }
    }
  )

  timesteps = args.iterations

  queries = queries

  for query in queries:
    qid = query["qid"]
    question = query["question"]
    choices = query.get("choices", None)
    answer = query.get("answer", None)
    mesa_model = OpinionModel(personas,
                              embeddings,
                              question,
                              qid, 
                              J,
                              pi,
                              timesteps,
                              model_name=args.model,
                              mode=args.mode,
                              choices=choices,
                              answer=answer
                              )

    print(f"Running model for question ID: {qid} ...")
    mesa_model.run()
    print(
      f"Model run completed for question ID: {qid}. "
      f"Output saved to outputs/{args.mode}/json/{qid}.json"
    )

  print("All simulations completed.")
  print("For visualization, use personal/mesa/visualize.py")

if __name__ == "__main__":
  main()