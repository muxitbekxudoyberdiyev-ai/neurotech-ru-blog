from typer.testing import CliRunner
from src.main import app

def test_status_command():
    result = CliRunner().invoke(app, ["status"])
    assert result.exit_code == 0
    assert "dry-run" in result.stdout
