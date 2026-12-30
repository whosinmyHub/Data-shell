from data_shell.console import Console
from data_shell.session import Session, DataSet

NO_LOADED_FILE = "Please load a file first."


def empty(console: Console, session: Session, dataset: DataSet | None = None) -> bool:
    if dataset is None:
        return True

    elif session.dataset is None:
        console.say(NO_LOADED_FILE)
        return True

    else:
        return False
