"""
Backward-compatibility bridge for DermAI Image Quality Assessment.
The canonical module is now located at `preprocessing.image_quality`.
"""

from preprocessing.image_quality import CONFIG, SERIOUS, assess_image_quality

__all__ = ["CONFIG", "SERIOUS", "assess_image_quality"]
