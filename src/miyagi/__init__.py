"""Miyagi: a personal organiser of programming katas."""

from importlib.metadata import version

__version__ = version("miyagi")


class MiyagiError(Exception):
    """A refusal or failure to report to the user, as is, without a traceback."""
