from __future__ import annotations

from baseline_common import load_config, verify_frozen_inputs


def test_frozen_hashes_match_expected() -> None:
    config = load_config()
    observed = verify_frozen_inputs(config)
    assert observed["pool"]["sha256"] == config["expected_pool_sha256"]
    assert observed["lock"]["sha256"] == config["expected_lock_sha256"]

