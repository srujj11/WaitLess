from waitless.common.version import APP_VERSION, get_version


def test_get_version_returns_expected_semver() -> None:
    assert get_version() == APP_VERSION
    assert get_version() == "0.1.0"
