from pathlib import Path
from data_shell.console import Console
from data_shell.session import Session, DataSet
from data_shell.registry import Invocation, CommandSpec, Positional, CommandError

from data_shell.commands.shared import PATH_PROMPT
from data_shell.model.data_file import load_data_from_file

from collections.abc import Callable
from pydantic import ValidationError, BaseModel

FILE_NOT_FOUND = "File not found."
UNREADABLE = "Unable to read file."
INVALID_FILE = (
    "Invalid file. Please load a valid csv, txt, json, xlsx, or parquet file."
)
LOADED = "File loaded successfully."

LoadError = OSError | ValidationError | ValueError
"""Why a file couldn't be loaded. Each command words it its own way."""


def read_into_session(
    session: Session,
    path: Path,
    loader: Callable[[type[BaseModel], Path, str], DataSet] = load_data_from_file,
    deliminator: str = ",",
) -> LoadError | None:
    try:
        data = loader(DataSet, path, deliminator)

        if isinstance(data, Exception):
            return data

    except (OSError, ValidationError, ValueError) as error:
        return error

    session.dataset = data
    session.dataset_path = path.resolve()
    session.dataset_clean = None

    return None


def load_handler(console: Console, session: Session, invocation: Invocation) -> None:
    path = Path(str(invocation.get("path"))).expanduser()
    res = read_into_session(session, path)
    if res is not None:
        # raise CommandError(res)
        console.say(INVALID_FILE)
    else:
        console.say(LOADED)


def load_builder(
    console: Console, session: Session, invocation: Invocation
) -> Invocation | None:
    while True:
        ask = console.ask(PATH_PROMPT).strip()
        res = read_into_session(session, Path(ask).expanduser())

        if res is None:
            return invocation.with_values({"path": ask})

        else:
            console.say(INVALID_FILE)
        return


SPECS = (
    CommandSpec(
        "load",
        positionals=(Positional("path", help="file to load data from"),),
        description="Load data from a file",
        handler=load_handler,
        builder=load_builder,
    ),
)
