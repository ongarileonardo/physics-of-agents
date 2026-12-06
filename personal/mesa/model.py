import json
from pathlib import Path
from lib.datagen.utils import Pi
from typing import Optional, Callable
import mesa 
import numpy as np
from personal.mesa.LLMService import LLMService
from personal.mesa.agents import OpinionAgent

class OpinionModel(mesa.Model):
  """A Mesa-based agent-based model of LLM-driven agents and opinion dynamics.

  The model represents a population of agents, each characterized by a
  persona, interacting within an opinion space. Their opinions and
  interactions are governed by a coupling matrix and personal profiles.

  Args:
      personas (list[str]): List of persona descriptions defining the
          characteristics and behavior of each LLM-driven agent.
      persona_embeddings (list[list[float]]): PCA10 embedding for each persona.
      question (str): Question or topic presented to the agents, around
          which opinions and interactions are organized.
      qid (str): Unique identifier for the question, used for tracking
      J (np.ndarray): Interaction or coupling matrix encoding the
          influence between agents.
      pi (Pi): Probability distribution or model component governing
          the opinion dynamics. In practice, this is a Callable object
          that returns an LLM response.
      timesteps (int): Number of communication steps.
      name (str, optional): Identifier assigned to the model instance.
          Defaults to ``"test_0"``.
      model_name (str, optional): Name of the LLM used for this run.
          Defaults to ``None``.
      mode (str, optional): Subjective or Objective, regarding questions.
          Defaults to ``"subjective"``.
      choices (dict[str, str], optional): Mapping of possible choices
          and their descriptions, if the model operates in objective
          mode. Defaults to ``None``.
      answer (str, optional): Correct answer for the question, if applicable.
      k (int, optional): Number of sample for each individual agent at 
          a certain time. Defaults to ``1``.
      seed (int, optional): Random seed for reproducibility. Defaults
          to ``None``.

  """

  def __init__(
    self,
    personas: list[str],
    persona_embeddings: list[list[float]],
    question: str,
    qid: str,
    J: np.ndarray,
    pi: Pi,
    timesteps: int,
    *,
    name: str = "test_0",
    model_name: Optional[str] = None,
    mode: str = "subjective",
    choices: Optional[dict[str, str]] = None,
    answer: Optional[str] = None,
    k: int = 1,
    seed: Optional[int] = None,
  ):
    super().__init__(seed=seed)

    if mode not in {"subjective", "objective"}:
      raise ValueError("mode must be 'subjective' or 'objective'")

    self.name = name
    self.model_name = model_name
    self.question = question
    self.qid = qid
    self.J = np.asarray(J, dtype=np.int8).copy()
    self.mode = mode
    self.choices = choices
    self.answer = answer
    self.timesteps = timesteps
    if persona_embeddings is not None and len(persona_embeddings) != len(personas):
      raise ValueError("persona_embeddings must contain one embedding per persona")

    self.llm = LLMService(pi=pi)
    self.opinion_agents = [
      OpinionAgent(
        model=self,
        agent_index=i,
        persona=persona,
        embedding_pca10=persona_embeddings[i],
      ) for i, persona in enumerate(personas)
    ]
    self.round = 0
    self.k = k

  def distribute_messages(self):
    for agent in self.opinion_agents:
      i = agent.agent_index
      message = agent.message_history[-1]
      for other_agent in self.opinion_agents:
        j = other_agent.agent_index
        if self.J[i, j] > 0:
          other_agent.receive_message(message, agree=True)
        elif self.J[i, j] < 0:
          other_agent.receive_message(message, agree=False)

  def save_output(self) -> None:
    output = {
      "qid": self.qid,
      "model": self.model_name,
      "question": self.question,
      "choices": self.choices,
      "answer": self.answer,
      "mode": self.mode,
      "agents": [
        {
          "index": agent.agent_index,
          "persona": agent.persona,
          "embedding_pca10": agent.embedding_pca10,
          "spins": agent.spin_history,
          "messages": agent.message_history,
        }
        for agent in self.opinion_agents
      ],
      "J": self.J.tolist(),
    }
    output_dir = Path(__file__).parent / "outputs" / self.mode / "json"
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / f"{self.qid}.json"
    with output_path.open("w", encoding="utf-8") as file:
      json.dump(output, file, ensure_ascii=False, indent=2)
      file.write("\n")

  def run(self):
    agents=self.opinion_agents

    # initial opinion sample
    self.llm.run_concurrent(
      task=lambda agent: agent.sample_spin(k=self.k),
      agents=agents
    )

    for t in range(self.timesteps):
      messages = self.llm.run_concurrent(
        task=lambda agent: agent.generate_message(),
        agents=agents,
      )

      self.distribute_messages()

      self.llm.run_concurrent(
        task=lambda agent: agent.sample_spin(k=self.k),
        agents=agents,
      )

      self.round += 1

    self.save_output()