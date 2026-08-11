from openfic_mcp.compatibility import CompatibilityStatus, evaluate_compatibility


def test_zero_version_is_known_read_only_baseline() -> None:
    result = evaluate_compatibility("0.0.0")

    assert result.status is CompatibilityStatus.READ_ONLY
    assert result.read_allowed
    assert not result.write_allowed
