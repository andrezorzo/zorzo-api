"""Number checks shared by the dashboard's readers of the rule files (`limits.yaml`, `models.yaml`)."""

import math
from typing import Any, TypeIs


def is_finite_number(value: Any) -> TypeIs[int | float]:
    """An int or a float that is finite; a bool is refused."""
    return not isinstance(value, bool) and isinstance(value, int | float) and math.isfinite(value)
