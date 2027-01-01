"""Packet latency, jitter budget and handover audit engine.

This package initialiser deliberately imports nothing: the web service imports
``packet_sla_audit.api`` and must never pull in DuckDB or PyYAML.
"""

__version__ = "1.0.0"
