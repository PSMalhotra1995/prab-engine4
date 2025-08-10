from pydantic import BaseModel
from typing import List, Dict, Any
import yaml

class RulesConfig(BaseModel):
    app: Dict[str, Any]
    language: Dict[str, Any]
    pathways: Dict[str, Any]
    mdts: List[str]
    summary_framework: Dict[str, Any]
    queries: Dict[str, str]
    logic: Dict[str, Any]
    plan_blocks: Dict[str, str]
    redaction: Dict[str, Any]

    @staticmethod
    def load_from_file(path: str) -> "RulesConfig":
        with open(path, "r") as f:
            data = yaml.safe_load(f)
        return RulesConfig(**data)
