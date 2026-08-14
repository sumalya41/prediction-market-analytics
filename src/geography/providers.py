from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path

import pandas as pd

from src.common import ProviderUnavailableError


class TrafficEvidenceProvider(ABC):
    @abstractmethod
    def get_country_shares(self) -> pd.DataFrame:
        raise NotImplementedError


class WalletEvidenceProvider(ABC):
    @abstractmethod
    def get_country_wallet_counts(self) -> pd.DataFrame:
        raise NotImplementedError


class SocialEvidenceProvider(ABC):
    @abstractmethod
    def get_country_interest(self) -> pd.DataFrame:
        raise NotImplementedError


class RegulatoryEvidenceProvider(ABC):
    @abstractmethod
    def get_accessibility(self) -> pd.DataFrame:
        raise NotImplementedError


class PlatformActivityProvider(ABC):
    @abstractmethod
    def get_platform_totals(self) -> pd.DataFrame:
        raise NotImplementedError


class ParticipantEvidenceProvider(ABC):
    @abstractmethod
    def get_country_participant_shares(self) -> pd.DataFrame:
        raise NotImplementedError


class SyntheticTrafficProvider(TrafficEvidenceProvider):
    def __init__(self, data_dir: str | Path):
        self.data_dir = Path(data_dir)

    def get_country_shares(self) -> pd.DataFrame:
        path = self.data_dir / "synthetic" / "traffic" / "synthetic_traffic.csv"
        df = pd.read_csv(path)
        df["evidence_level"] = "synthetic"
        return df


class SyntheticWalletProvider(WalletEvidenceProvider):
    def __init__(self, data_dir: str | Path):
        self.data_dir = Path(data_dir)

    def get_country_wallet_counts(self) -> pd.DataFrame:
        path = self.data_dir / "synthetic" / "wallets" / "synthetic_wallets.csv"
        return pd.read_csv(path)


class SyntheticSocialProvider(SocialEvidenceProvider):
    def __init__(self, data_dir: str | Path):
        self.data_dir = Path(data_dir)

    def get_country_interest(self) -> pd.DataFrame:
        path = self.data_dir / "synthetic" / "social" / "synthetic_social.csv"
        return pd.read_csv(path)


class SyntheticRegulatoryProvider(RegulatoryEvidenceProvider):
    def __init__(self, data_dir: str | Path):
        self.data_dir = Path(data_dir)

    def get_accessibility(self) -> pd.DataFrame:
        path = self.data_dir / "synthetic" / "regulation" / "synthetic_regulatory.csv"
        return pd.read_csv(path)


class SyntheticPlatformActivityProvider(PlatformActivityProvider):
    def __init__(self, data_dir: str | Path):
        self.data_dir = Path(data_dir)

    def get_platform_totals(self) -> pd.DataFrame:
        path = self.data_dir / "synthetic" / "platform_activity" / "synthetic_platform_activity.csv"
        return pd.read_csv(path)


class SyntheticParticipantProvider(ParticipantEvidenceProvider):
    def __init__(self, data_dir: str | Path):
        self.data_dir = Path(data_dir)

    def get_country_participant_shares(self) -> pd.DataFrame:
        path = self.data_dir / "synthetic" / "platform_activity" / "synthetic_participants.csv"
        return pd.read_csv(path)


def get_evidence_provider(evidence_type: str, mode: str, data_dir: str | Path):
    data_dir = Path(data_dir)

    if mode == "synthetic":
        mapping = {
            "traffic": SyntheticTrafficProvider,
            "wallet": SyntheticWalletProvider,
            "social": SyntheticSocialProvider,
            "regulation": SyntheticRegulatoryProvider,
            "platform_activity": SyntheticPlatformActivityProvider,
            "participant": SyntheticParticipantProvider,
        }
        if evidence_type in mapping:
            return mapping[evidence_type](data_dir)
        raise ProviderUnavailableError(f"Synthetic provider for {evidence_type} is not implemented.")

    if mode == "production":
        raise ProviderUnavailableError(
            f"Production provider for {evidence_type} is not available yet. Refusing to fall back to synthetic data."
        )

    raise ProviderUnavailableError(f"Unknown mode: {mode}")
