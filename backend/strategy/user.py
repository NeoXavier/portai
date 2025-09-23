# user.py - User context and position management
from dataclasses import dataclass
from typing import Optional, List, Dict
from .types import PositionInfo, UserContext

# Re-export types for convenience
__all__ = ['PositionInfo', 'UserContext']