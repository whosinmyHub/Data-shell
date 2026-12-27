"""Loading in data from a file (csv, txt, xlsx, json, or parquet) with validation"""

import os
import pandas as pd

from pydantic import BaseModel, ValidationError
from data_shell.session import DataSet


def load_data_from_file[T: BaseModel](
    file_class: type[T], path: str | os.PathLike[str], sep: str = ","
) -> T:
    """Loads a dataframe from a path

    Parameters:
        file_class: Pydantic model class used to validate the loaded data
        path: Filesystem path to the document
        sep: Optional deliminator

    Raises:
        TODO

    Return:
        A 'file_class' instance of the file from 'path'
    """
    df = find_file_type_import(path, sep)
    if not isinstance(df, pd.DataFrame):
        return df

    return file_class.model_validate({"dataset": df})


def find_file_type_import(path, delim):
    # Source - https://stackoverflow.com/a/74591806
    # Posted by ljdyer, modified by community. See post 'Timeline' for change history
    # Retrieved 2026-12-16, License - CC BY-SA 4.0

    # Total file extensions possible for importing data
    read_functions = {
        "csv": pd.read_csv,
        "xlsx": pd.read_excel,
        "txt": pd.read_csv,
        "parquet": pd.read_parquet,
        "json": pd.read_json,
    }
    try:
        [df] = [
            read(path)
            for file_ext, read in read_functions.items()
            if path.name.endswith(file_ext)
        ]
    except ValueError as error:
        return error

    return df
