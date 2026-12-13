"""Tests for Part B deployment artifacts: Dockerfile, .dockerignore, .env.example, and docs/DEPLOYMENT.md."""
import os


def test_dockerfile_security_healthcheck_and_dockerignore():
    assert os.path.isfile("Dockerfile")
    df = open("Dockerfile", encoding="utf-8").read()
    assert "-slim" in df
    assert "USER " in df and "USER root" not in df.splitlines()[-1]
    assert "HEALTHCHECK" in df
    assert "app.api:app" in df
    assert "data/raw_docs" not in df

    assert os.path.isfile(".dockerignore")
    di = open(".dockerignore", encoding="utf-8").read()
    for ignored in (".env", "data/raw_docs", "data/cache", ".git"):
        assert ignored in di


def test_env_example_and_deployment_guide():
    env_ex = open(".env.example", encoding="utf-8").read()
    assert "GEMINI_API_KEY=" in env_ex
    assert "AIza" not in env_ex

    assert os.path.isfile("docs/DEPLOYMENT.md")
    dep = open("docs/DEPLOYMENT.md", encoding="utf-8").read()
    for term in (
        "Hugging Face Spaces",
        "Render",
        "data/raw_docs",
        "Secrets",
        "licensing",
        "copyright",
        "prebuilt",
    ):
        assert term.lower() in dep.lower()
