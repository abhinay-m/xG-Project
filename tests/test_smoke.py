from pathlib import Path


def test_project_root_contains_prd() -> None:
    assert (Path(__file__).parents[1] / "xg_analytics_prd.pdf").is_file()
