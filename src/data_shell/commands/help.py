"""The 'help' command: list every command & what it does"""

from collections.abc import Iterable

from data_shell.registry import (
    CommandError,
    CommandSpec,
    Invocation,
    Positional,
    Registry,
)
from data_shell.console import Console
from data_shell.session import Session

COLUMN = 44
"""Usage strings up to this width get their description on the same line."""


def format_help(specs: Iterable[CommandSpec]) -> list[str]:
    """One ``usage  description`` line per spec; long usages put the description below."""
    specs = list(specs)
    if not specs:
        return []
    width = min(max(len(spec.usage) for spec in specs), COLUMN)
    lines = []
    for spec in specs:
        if len(spec.usage) <= width:
            lines.append(f"  {spec.usage.ljust(width)}  {spec.description}".rstrip())
        else:
            lines.append(f"  {spec.usage}")
            if spec.description:
                lines.append(f"  {' ' * width}  {spec.description}")
    return lines


def help_spec(registry: Registry) -> CommandSpec:
    """
    Build the help command over 'registry'
    """

    def handler(console: Console, session: Session, invocation: Invocation) -> None:
        cmd = invocation.get("command")
        specs = list(registry)
        if cmd and not specs:
            raise CommandError(f"Unknown command: {cmd}")
        for line in format_help(specs):
            console.say(line)

    return CommandSpec(
        "help",
        positionals=(Positional("command", required=False, help="show onecommand"),),
        description="List commands, or show one command",
        handler=handler,
    )
