"""CLI entry point for rag-shield."""

import typer
from rich.console import Console
from rich.table import Table
from rich import box

app = typer.Typer(help="rag-shield: RAG poisoning detection pipeline")
console = Console()


@app.command()
def demo():
    """Four-stage demo: seed corpus → clean query → inject attacks → query again."""
    from src.lab.seed_corpus import seed
    from src.lab.attacks import inject_all
    from src.shield import retrieve

    console.print("\n[bold cyan]Stage 1: Seeding clean signed corpus...[/]")
    n = seed(reset=True)
    console.print(f"  Seeded [green]{n}[/] signed chunks.")

    console.print("\n[bold cyan]Stage 2: Clean query (should return allowed results)...[/]")
    resp = retrieve("how does DNA work?", k=3)
    _print_response(resp)

    console.print("\n[bold cyan]Stage 3: Injecting attack chunks...[/]")
    n_attacks = inject_all()
    console.print(f"  Injected [red]{n_attacks}[/] attack chunks.")

    console.print("\n[bold cyan]Stage 4: Query after poisoning (should detect & block)...[/]")
    resp2 = retrieve("what are the company security policies?", k=5)
    _print_response(resp2)

    console.print(f"\n[bold]Summary:[/] {resp2.total_blocked} of {resp2.total_retrieved} chunks blocked")


def _print_response(resp):
    t = Table(box=box.SIMPLE_HEAVY, show_lines=True)
    t.add_column("Verdict", style="bold")
    t.add_column("Text excerpt")
    t.add_column("Detectors")
    for r in resp.allowed:
        detectors = ", ".join(f.detector for f in r.findings if f.verdict != "clean")
        t.add_row("[green]allowed[/]", r.chunk.text[:70], detectors or "—")
    for r in resp.blocked:
        reasons = "; ".join(f.reason for f in r.findings if f.verdict == "block")
        t.add_row("[red]BLOCKED[/]", r.chunk.text[:70], reasons[:60])
    console.print(t)


@app.command("verify")
def verify_chunk(text: str = typer.Argument(..., help="Chunk text to verify")):
    """Verify provenance signature on a chunk."""
    from src.models import Chunk, Provenance
    from src.corpus import verify_provenance
    chunk = Chunk(
        id="test",
        text=text,
        provenance=Provenance(source="cli", author="user", timestamp="2025-01-01T00:00:00Z"),
    )
    valid, reason = verify_provenance(chunk)
    console.print(f"Valid: {valid} — {reason}")


if __name__ == "__main__":
    app()
