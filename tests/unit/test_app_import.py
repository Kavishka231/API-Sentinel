"""Smoke test for the application package."""


def test_app_package_imports() -> None:
    import app

    assert app.__name__ == "app"

