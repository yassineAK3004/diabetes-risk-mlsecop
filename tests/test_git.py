from src.check_git import valid_route


def test_gitflow():
    assert valid_route("feature/12-data-validation", "develop")
    assert not valid_route("feature/12-data-validation", "main")
    assert not valid_route("feature/test", "develop")
    assert valid_route("release/1.0.0", "main")
    assert valid_route("hotfix/1.0.1", "develop")
