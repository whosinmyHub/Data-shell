from data_shell.console import Console
from data_shell.session import Session
from data_shell.registry import Invocation, CommandSpec
from data_shell.model.common_ops import empty

def clean_handler(console: Console, session: Session, invocation: Invocation) -> None:
    if not empty(console, session):
        data = session.dataset.dataset
        cleaned = data.fillna(0, inplace=True)
        session.dataset_clean = cleaned


SPECS = (
    CommandSpec(
        "clean",
        positionals=[],
        description="Clean the loaded dataset",
        handler=clean_handler,
        builder=None,
        ),
    )
