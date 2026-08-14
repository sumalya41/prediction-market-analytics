from __future__ import annotations

from abc import ABC, abstractmethod

import pandas as pd


class RegulatoryEvidenceProvider(ABC):
    @abstractmethod
    def get_accessibility(self) -> pd.DataFrame:
        raise NotImplementedError


class SyntheticRegulatoryProvider(RegulatoryEvidenceProvider):
    def __init__(self, data_dir):
        self.data_dir = data_dir

    def get_accessibility(self) -> pd.DataFrame:
        return pd.read_csv(self.data_dir / "synthetic" / "regulation" / "synthetic_regulatory.csv")
