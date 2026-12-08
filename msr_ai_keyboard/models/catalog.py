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
    name="Qwen3 4B · Q4_K_M",
    repo_id="Qwen/Qwen3-4B-GGUF",
    filename="Qwen3-4B-Q4_K_M.gguf",
    approximate_size="About 2.5 GB",
    description="A compact multilingual general-purpose model under Apache-2.0. Check hardware needs before downloading.",
)
