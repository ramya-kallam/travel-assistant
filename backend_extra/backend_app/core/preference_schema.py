from pydantic import BaseModel
from typing import Dict, Optional

class SoftPreferences(BaseModel):
    interest_weights: Dict[str, float]
    pace_preference: Optional[str]
    crowd_tolerance: Optional[float]
    cost_sensitivity: Optional[float]
    explanation: Optional[str]
