import typer
from rich import print

app = typer.Typer(help="RU AI Media Factory CLI")

@app.command()
def status():
    print("[bold green]RU AI Media Factory[/bold green]")
    print("Status: scaffold initialized")
    print("Publishing: dry-run (no upload will occur)")
    print("Next milestone: research MVP")

if __name__ == "__main__":
    app()
