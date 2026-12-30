import pytest
from test_helpers import TestConsole

from data_shell.model.data_file import load_data_from_file
from data_shell.commands.load import (
    load_builder,
    load_handler,
    read_into_session,
    SPECS as LOAD_SPEC,
    LOADED,
    INVALID_FILE,
)
from data_shell.session import Session, DataSet
from data_shell.registry import Invocation

INVOCATION = Invocation(LOAD_SPEC[0])
SESSION = Session()


def test_invalid_doc_type(invalid_document):
    console = TestConsole([f"load {invalid_document}"])
    load_handler(console, Session(), INVOCATION)
    assert INVALID_FILE in console.output


def test_csv_load(valid_csv):
    res = read_into_session(SESSION, valid_csv)
    assert res is None
    stored_dataset = getattr(SESSION, "dataset", None)
    assert stored_dataset is not None
    df = stored_dataset.dataset
    assert df.equals(load_data_from_file(DataSet, valid_csv).dataset)
    assert SESSION.dataset_path == valid_csv

    console = TestConsole([f"load {str(valid_csv)}"])
    load_handler(
        console, SESSION, Invocation(LOAD_SPEC[0], positionals={"path": valid_csv})
    )
    assert LOADED in console.output
