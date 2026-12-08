"""Small, curated starter catalog for the first local release."""
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class ModelSpec:
    name: str
    repo_id: str
    filename: str
    approximate_size: str
    description: str


STARTER_MODEL = ModelSpec(
    name="Qwen2.5 3B Instruct · Q4_K_M",
    repo_id="Qwen/Qwen2.5-3B-Instruct-GGUF",
    filename="qwen2.5-3b-instruct-q4_k_m.gguf",
    approximate_size="About 2.1 GB",
    description="A compact general-purpose chat model. Check its model license and hardware needs before downloading.",
)
