from dataclasses import dataclass, field
from pathlib import Path
from pydantic import BaseModel, ConfigDict, model_validator, Field
import pandas as pd


@dataclass
class DataSet(BaseModel):
    """
    Represents a dataset being used in the application's shell session
    """

    # Each DataSet is a pandas DataFrame
    dataset: pd.DataFrame = Field(default_factory=pd.DataFrame)

    # Pydantic is unable to generate pydantic-core schema
    # for <class 'pandas.DataFrame'>, so model_config bypasses
    # validation & serialization.
    # TODO: FIX
    model_config = ConfigDict(arbitrary_types_allowed=True)

    @model_validator(mode="after")
    def _validate_dataframe(self):
        """TODO: FIX"""
        return self

    def length(self) -> int:
        return len(self.dataset)



@dataclass
class Session:
    """
    Represents the running shell session
    """

    # The in-memory dataset loaded in by the user
    dataset: DataSet | None = None

    # Where 'dataset' was initially loaded from
    dataset_path: Path | None = None

    # The cleaned version of 'dataset'
    dataset_clean: DataSet | None = None
