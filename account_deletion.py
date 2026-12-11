"""Compatibility import for running the example directly from the repository root."""

from src.account_deletion import (
    GameAccount,
    InfraiClient,
    InfraiError,
    LiveEvent,
    ModerationItem,
    PlayerAsset,
    Transport,
    account_is_deletable,
    delete_account,
)

__all__ = [
    "GameAccount",
    "InfraiClient",
    "InfraiError",
    "LiveEvent",
    "ModerationItem",
    "PlayerAsset",
    "Transport",
    "account_is_deletable",
    "delete_account",
]
