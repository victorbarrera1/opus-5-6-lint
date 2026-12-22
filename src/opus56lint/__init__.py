"""Find Claude Opus 5.6 request settings that return a 400 or quietly cost you."""

from .checks import Finding, check_request, check_settings, check_source, load_rules

__all__ = ["Finding", "check_request", "check_settings", "check_source", "load_rules"]
__version__ = "0.1.0"
