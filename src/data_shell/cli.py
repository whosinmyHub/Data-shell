import argparse
import sys
from collections.abc import Iterable, Sequence

from data_shell.session import Session
from data_shell.console import StdConsole, Console
from data_shell.commands.help import help_spec, format_help
from data_shell.commands.load import SPECS as LOAD_SPEC
from data_shell.commands.show import SPECS as SHOW_SPEC
from data_shell.registry import (
    CommandError,
    CommandSpec,
    Invocation,
    QuitShell,
    Registry,
    UnknownCommand,
    evaluate,
)

COMMANDS: tuple[CommandSpec, ...] = (*LOAD_SPEC, *SHOW_SPEC)

INVALID_CHOICE = "Invalid choice."
PROMPT = "> "
GOODBYE = "Goodbye."


def _quit(console: Console, session: Session, invocation: Invocation) -> None:
    raise QuitShell


QUIT = CommandSpec("quit", description="Leave the shell", handler=_quit)
EXIT = CommandSpec("exit", description="Same as quit", handler=_quit)


def ensure_quit(console: Console) -> bool:
    return True


def build_registry(specs: Iterable[CommandSpec] = COMMANDS) -> Registry:
    """Feature specs plus the shell's own ``help``, ``quit``, and ``exit``."""
    registry = Registry(specs)
    registry.register(help_spec(registry), QUIT, EXIT)
    return registry


def show_commands(console: Console, registry: Registry) -> None:
    console.say("")
    console.say("Commands: ")
    for line in format_help(registry):
        console.say(line)
    console.say("")


def welcome(console: Console) -> None:
    console.say("Welcome")
    console.say("Type help to see possible commands.")


def run(console: Console, session: Session, registry: Registry | None = None) -> None:

    registry = registry if registry is not None else build_registry()
    welcome(console)

    while True:
        try:
            line = console.ask(PROMPT)
        except (EOFError, KeyboardInterrupt):
            console.say("")
            return
        if not line.strip():
            continue
        try:
            evaluate(console, session, line, registry)
        except QuitShell:
            if ensure_quit(console):
                return
            else:
                continue
        except UnknownCommand:
            console.say(INVALID_CHOICE)
            show_commands(console, registry)
        except CommandError as exc:
            console.say(str(exc))
        except (EOFError, KeyboardInterrupt):
            console.say("")


def parse_arguments(args: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="data", description="Perform eda & predicitive modeling on your data."
    )

    parser.add_argument(
        "dataset",
        nargs="?",
        help="Load an initial dataset upon running the application",
    )

    arguments = parser.parse_args(args)
    return arguments


def main(argv: Sequence[str] | None = None) -> None:
    arguments = parse_arguments(argv)
    run(StdConsole(), Session())


if __name__ == "__main__":
    main()
