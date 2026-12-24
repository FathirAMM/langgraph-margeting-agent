import re
from pathlib import Path

import dotenv
from langchain_core.messages import HumanMessage
from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.prompt import Prompt

dotenv.load_dotenv()

from src.config import settings  # noqa: E402  (load .env first)
from src.graph import build_graph  # noqa: E402
from src.routing import latest_draft  # noqa: E402

console = Console()

COLORS = {
    "Supervisor": "magenta",
    "Senior_Researcher": "blue",
    "Content_Strategist": "green",
    "SEO_Optimizer": "yellow",
    "Visual_Designer": "red",
    "Compliance_Officer": "cyan",
}


def display_welcome():
    console.print(Panel.fit(
        "[bold cyan]Marketing Agency Multi-Agent System[/bold cyan]\n"
        "[dim]Powered by LangGraph & OpenAI[/dim]",
        border_style="cyan",
    ))


def print_agent_output(agent_name: str, content: str):
    color = COLORS.get(agent_name, "white")
    console.print(f"\n[bold {color}]--- {agent_name} ---[/bold {color}]")
    console.print(Markdown(content))


def save_draft(thread_id: str, text: str) -> Path:
    """Write the final article to outputs/<thread>.md and return the path."""
    folder = Path(settings.output_dir)
    folder.mkdir(parents=True, exist_ok=True)
    safe = re.sub(r"[^A-Za-z0-9_.-]+", "_", thread_id) or "draft"
    path = folder / f"{safe}.md"
    path.write_text(text, encoding="utf-8")
    return path


def main():
    display_welcome()
    graph = build_graph()

    thread_id = Prompt.ask("Enter a Thread ID to resume or press Enter for a new session", default="default_thread")
    config = {"configurable": {"thread_id": thread_id}, "recursion_limit": settings.recursion_limit}

    while True:
        console.print("\n")
        user_input = Prompt.ask("[bold]Enter your marketing request[/bold] (or 'quit' to exit)")
        if user_input.strip().lower() in ("quit", "exit"):
            console.print("[bold red]Goodbye![/bold red]")
            break
        if not user_input.strip():
            continue

        inputs = {"messages": [HumanMessage(content=user_input)]}
        ok = True
        with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}"),
                      transient=True, console=console) as progress:
            progress.add_task("[cyan]Agents are working...", total=None)
            try:
                for step in graph.stream(inputs, config=config):
                    for key, value in step.items():
                        if key == "Supervisor":
                            progress.console.print(f"[dim]Supervisor routed to: {value.get('next')}[/dim]")
                        elif value and "messages" in value:
                            print_agent_output(key, value["messages"][-1].content)
            except Exception as e:
                ok = False
                console.print(f"[bold red]An error occurred:[/bold red] {e}")

        if not ok:
            continue
        draft = latest_draft(graph.get_state(config).values.get("messages", []))
        if draft:
            path = save_draft(thread_id, draft)
            console.print(Panel(f"[bold green]Task Complete![/bold green] Final draft saved to {path}",
                                border_style="green"))
        else:
            console.print(Panel("[bold green]Task Complete![/bold green]", border_style="green"))


if __name__ == "__main__":
    main()
