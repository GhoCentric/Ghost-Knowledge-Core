"""Private evaluation preview; not the production Ghost Knowledge package."""
from .api import KnowledgeWorld, KnowledgeError, ActorView, save_new, load, copy_v4
__version__ = "0.1.0.dev1"
__all__ = ["KnowledgeWorld", "KnowledgeError", "ActorView", "save_new", "load", "copy_v4"]
