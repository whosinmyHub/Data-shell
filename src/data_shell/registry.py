import shlex
from collections.abc import Callable, Iterable, Iterator, Sequence
from dataclasses import dataclass, field

from data_shell.console import Console
from data_shell.session import Session

NOT_IMPLEMENTED = "{name} is not implemented yet."
RUNNING = "Running: {line}"


class CommandError(Exception):
    """A command line that cannot run. The message is shown to the user as-is."""


class UnknownCommand(CommandError):
    """The first word matches no registered command."""


class QuitShell(Exception):
    """Raised by the quit command; the REPL catches it and exits."""


@dataclass(frozen=True)
class Positional:
    """One positional argument. ``choices`` (lowercase) restricts and normalizes the value."""

    name: str
    required: bool = True
    choices: tuple[str, ...] = ()
    help: str = ""

    @property
    def usage(self) -> str:
        inner = "|".join(self.choices) if self.choices else self.name
        return f"<{inner}>" if self.required else f"[<{inner}>]"


@dataclass(frozen=True)
class Option:
    """One ``--name value`` option, or a bare ``--name`` flag when ``flag`` is true."""

    name: str
    required: bool = False
    choices: tuple[str, ...] = ()
    flag: bool = False
    help: str = ""

    @property
    def usage(self) -> str:
        if self.flag:
            text = f"--{self.name}"
        else:
            value = "|".join(self.choices) if self.choices else self.name.upper()
            text = f"--{self.name} {value}"
        return text if self.required else f"[{text}]"


@dataclass(frozen=True)
class Invocation:
    """A parsed command: the spec plus whichever positionals and options were given."""

    spec: "CommandSpec"
    positionals: dict[str, str] = field(default_factory=dict)
    options: dict[str, str | bool] = field(default_factory=dict)

    def get(self, name: str, default: str | bool | None = None) -> str | bool | None:
        """Value of a positional or option by name, or ``default`` when absent."""
        if name in self.positionals:
            return self.positionals[name]
        return self.options.get(name, default)

    def missing(self) -> tuple[str, ...]:
        """Names of required positionals and options that were not given."""
        names = [
            p.name
            for p in self.spec.positionals
            if p.required and p.name not in self.positionals
        ]
        names += [
            f"--{o.name}"
            for o in self.spec.options
            if o.required and o.name not in self.options
        ]
        return tuple(names)

    def missing_with_choices(self) -> tuple[str, ...]:
        """Names of required positionals, their choices, and options that were not given."""
        names = [
            p.name + ": " + ", ".join(p.choices)
            for p in self.spec.positionals
            if p.required and p.name not in self.positionals
        ]
        names += [
            f"--{o.name}"
            for o in self.spec.options
            if o.required and o.name not in self.options
        ]
        return tuple(names)

    @property
    def complete(self) -> bool:
        return not self.missing()

    def with_values(
        self,
        positionals: dict[str, str] | None = None,
        options: dict[str, str | bool] | None = None,
    ) -> "Invocation":
        """A copy with extra values filled in; builders use this to complete a command."""
        return Invocation(
            self.spec,
            {**self.positionals, **(positionals or {})},
            {**self.options, **(options or {})},
        )

    def to_tokens(self) -> list[str]:
        tokens = [self.spec.cmd_name]
        if self.spec.cmd_noun:
            tokens.append(self.spec.cmd_noun)
        for positional in self.spec.positionals:
            if positional.name in self.positionals:
                tokens.append(self.positionals[positional.name])
        for option in self.spec.options:
            if option.name not in self.options:
                continue
            value = self.options[option.name]
            if option.flag:
                if value:
                    tokens.append(f"--{option.name}")
            else:
                tokens.extend([f"--{option.name}", str(value)])
        return tokens

    def to_line(self) -> str:
        """The command line that would reproduce this invocation, quoted for the shell."""
        return shlex.join(self.to_tokens())


Handler = Callable[[Console, Session, Invocation], None]
"""Does the work for a complete invocation. Never prompts for arguments."""

Builder = Callable[[Console, Session, Invocation], "Invocation | None"]
"""Prompts for whatever a partial invocation lacks; returns ``None`` when the user cancels."""


@dataclass(frozen=True)
class CommandSpec:
    """
    One command: its grammer, handler, and interactive builder
    """

    cmd_name: str
    cmd_noun: str = ""
    positionals: tuple[Positional, ...] = ()
    options: tuple[Option, ...] = ()
    description: str = ""
    handler: Handler | None = None
    builder: Builder | None = None

    @property
    def name(self) -> str:
        return f"{self.cmd_name}"

    @property
    def usage(self) -> str:
        parts = [self.name]
        parts.extend(p.usage for p in self.positionals)
        parts.extend(o.usage for o in self.options)
        return " ".join(parts)

    @property
    def implemented(self) -> bool:
        return self.handler is not None

    def parse(self, tokens: Sequence[str]) -> Invocation:
        """Parse the tokens that follow the verb and noun.

        Raises:
            CommandError: unknown option, missing option value, too many positionals,
                or a value outside its declared choices.
        """
        positionals: dict[str, str] = {} 
        options: dict[str, str | bool] = {} 
        by_name = {o.name: o for o in self.options}
        index = 0
        while index < len(tokens):
            token = tokens[index]
            index += 1
            if token.startswith("--") and len(token) > 2:
                name, has_inline, inline = token[2:].partition("=")
                option = by_name.get(name.lower())
                if option is None:
                    raise CommandError(f"Unknown option --{name}. Usage: {self.usage}")
                if option.flag:
                    if has_inline:
                        raise CommandError(
                            f"--{option.name} takes no value. Usage: {self.usage}"
                        )
                    options[option.name] = True
                    continue
                if has_inline:
                    value = inline
                elif index < len(tokens):
                    value = tokens[index]
                    index += 1
                else:
                    raise CommandError(
                        f"--{option.name} needs a value. Usage: {self.usage}"
                    )
                options[option.name] = _checked(
                    f"--{option.name}", value, option.choices
                )
                if (isinstance(options[option.name], CommandError)):
                   return options[option.name]

            else:
                position = len(positionals)
                if position >= len(self.positionals):
                    raise CommandError(f"Too many arguments. Usage: {self.usage}")
                positional = self.positionals[position]
                positionals[positional.name] = _checked(
                    positional.name, token, positional.choices
                )
                
                if (isinstance(positionals[positional.name], CommandError)):
                   return positionals[positional.name]

        return Invocation(self, positionals, options)


def _checked(label: str, value: str, choices: tuple[str, ...]) -> str:
    if not choices:
        return value
    lowered = value.lower()
    if lowered in choices:
        return lowered

    try:
        raise CommandError(f"{label} must be one of: {', '.join(choices)}.")
    except:
        return CommandError(f"{label} must be one of: {', '.join(choices)}.")


class Registry:
    """
    The commands the shell knows
    """

    def __init__(self, specs: Iterable[CommandSpec] = ()) -> None:
        self._specs: dict[tuple[str, str | None], CommandSpec] = {}
        self.register(*specs)

    def register(self, *specs: CommandSpec) -> None:
        for spec in specs:
            key = (spec.name.lower(), spec.name.lower() if spec.cmd_noun else None)
            if key in self._specs:
                raise ValueError(f"Command already registered: {spec.name}")
            self._specs[key] = spec

    def __iter__(self) -> Iterator[CommandSpec]:
        return iter(self._specs.values())

    def __len__(self) -> int:
        return len(self._specs)

    def for_command(self, cmd: str) -> list[CommandSpec]:
        wanted = cmd.lower()
        cmds = [spec for (c, _), spec in self._specs.items() if c == wanted]
        return cmds

    def resolve(
        self, tokens: Sequence[str], console: Console | None = None
    ) -> tuple[CommandSpec, list[str]]:
        """
        Returns the spec corressponding to the tokens

        Raises:
            UnkownCommand: the command is not registered
            CommandError: the command is wrong or missing
        """
        if not tokens:
            raise CommandError("Type a command, or help to list them.")

        cmd = tokens[0].lower()
        possibles = self.for_command(cmd)
        if not possibles:
            raise UnknownCommand(f"Unknown command: {tokens[0]}")

        direct = next((spec for spec in possibles if spec.cmd_noun is None), None)
        if direct is not None:
            return direct, list(tokens[1:])

        nouns = [spec.cmd_noun.lower() for spec in possibles if spec.cmd_noun]
        if len(tokens) > 1 and tokens[1].lower() in nouns:
            spec = possibles[nouns.index(tokens[1].lower())]
            return spec, list(tokens[2:])
        if len(possibles) == 1:
            return possibles[0], list(tokens[1:])

        noun_option = ", ".join(nouns)
        if len(tokens) > 1 or console is None:
            raise CommandError(f"{cmd} what? (({'/'.join(nouns)}): ", nouns)

        # chosen = ask_choice
        return possibles[0], []

    # return possibles[nouns.index(0)], []


def tokenize(line: str) -> list[str]:
    """
    Split a command line input
    """
    lexer = shlex.shlex(line, posix=True)
    lexer.whitespace_split = True
    lexer.commenter = ""
    lexer.escape = ""
    try:
        return list(lexer)
    except ValueError as exc:
        raise CommandError(f"Cannot parse that command: {exc}.") from None


def evaluate(
    console: Console,
    session: Session,
    line: str | Sequence[str],
    registry: Registry,
) -> None:
    """
    Run one command line

    Raises:
        CommandError: the line can't be turned into a runnable command
        QuitShell: the quit command was run
    """
    tokens = tokenize(line) if isinstance(line, str) else list(line)
    spec, rest = registry.resolve(tokens, console)

    if not spec.implemented:
        console.say(NOT_IMPLEMENTED.format(name=spec.cmd_name))
        return

    invocation = spec.parse(rest)
    if isinstance(invocation, CommandError):
        console.say(invocation)
        return

    if not invocation.complete:
        if spec.builder is None:
            missing = ", ".join(invocation.missing())
            raise CommandError(f"Missing {missing}. Usage: {spec.usage}")

        built = spec.builder(console, session, invocation)
        if built is None:
            return
        if not built.complete:
            missing = ", ".join(built.missing())
            raise CommandError(f"Still missing {missing}. Usage: {spec.usage}")
        console.say(RUNNING.format(line=built.to_line()))
        invocation = built

    assert spec.handler is not None
    spec.handler(console, session, invocation)
