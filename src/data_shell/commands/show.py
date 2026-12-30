from data_shell.console import Console
from data_shell.session import Session
from data_shell.registry import Invocation, CommandSpec, Positional
from data_shell.model.common_ops import empty

from tabulate import tabulate


def show_handler(console: Console, session: Session, invocation: Invocation) -> None:
    show_clean = len(invocation.positionals) > 0
    data = session.dataset_clean if show_clean else session.dataset
    empty_bool = empty(console, session, dataset=data)

    if not empty_bool:
        console.say(tabulate(data, headers="keys", tablefmt="psql"))
    elif session.dataset is None:
        console.say("No file has been loaded in.")
    else:
        console.say("No cleaned dataset available.")


SPECS = (
    CommandSpec(
        "show",
        positionals=(
            Positional(
                "clean",
                choices=("clean",),
                help="View the cleaned dataset",
                required=False,
            ),
        ),
        description="View the loaded dataset",
        handler=show_handler,
        builder=None,
    ),
)
