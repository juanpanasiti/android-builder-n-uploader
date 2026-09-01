"""Main CLI application using Typer and Rich."""

import asyncio
from pathlib import Path
import shutil
import subprocess
import sys

from rich.console import Console
from rich.panel import Panel
from rich.progress import BarColumn, DownloadColumn, Progress, TextColumn, TimeRemainingColumn
from rich.table import Table
import typer

from android_builder import __version__
from android_builder.config.manager import ConfigManager
from android_builder.core.pipeline import BuildPipeline
from android_builder.core.uploader import GoogleDriveUploader

app = typer.Typer(
    name="android-builder",
    help="Automated local EAS Android builds, APK renaming, and Google Drive upload.",
    no_args_is_help=False,
)
console = Console()


def version_callback(value: bool) -> None:
    if value:
        console.print(f"[bold cyan]android-builder[/bold cyan] version [green]{__version__}[/green]")
        raise typer.Exit()


@app.callback(invoke_without_command=True)
def main_callback(
    ctx: typer.Context,
    version: bool = typer.Option(
        None,
        "--version",
        "-v",
        help="Show version and exit.",
        callback=version_callback,
        is_eager=True,
    ),
) -> None:
    """Android Builder CLI entrypoint."""
    if ctx.invoked_subcommand is None:
        # If run inside an Expo project directory, auto-run build
        current_dir = Path(".").resolve()
        if (current_dir / "app.json").is_file() or (current_dir / "app.config.json").is_file():
            ctx.invoke(build, project_path=str(current_dir))
        else:
            console.print(
                Panel(
                    f"[bold cyan]Android Builder[/bold cyan] [green]v{__version__}[/green]\n\n"
                    "Automated Expo Android builds & Google Drive upload.\n\n"
                    "Available Commands:\n"
                    "  [bold green]ab build [path][/bold green]   Build, rename, and upload Android APK\n"
                    "  [bold green]ab auth login[/bold green]      Authenticate Google Drive with OAuth 2.0\n"
                    "  [bold green]ab doctor[/bold green]          Check configuration, credentials, and dependencies\n"
                    "  [bold green]ab gui[/bold green]             Open desktop management window\n\n"
                    "Run with [bold]--help[/bold] for detailed options.",
                    title="[bold blue]Welcome to Android Builder[/bold blue]",
                    border_style="cyan",
                )
            )


@app.command()
def build(
    project_path: str = typer.Argument(
        ".",
        help="Path to Expo project directory (defaults to current directory)",
    ),
    profile: str = typer.Option(
        "preview",
        "--profile",
        "-p",
        help="EAS build profile (default: preview)",
    ),
    drive_folder_id: str | None = typer.Option(
        None,
        "--folder-id",
        "-f",
        help="Override target Google Drive folder ID",
    ),
) -> None:
    """Build local Android APK with EAS, rename to <slug>-v<version>.apk, and upload to Google Drive."""
    target_dir = Path(project_path).expanduser().resolve()
    console.print(
        Panel(
            f"[bold]Target Project:[/bold] [cyan]{target_dir}[/cyan]\n"
            f"[bold]EAS Profile:[/bold]    [yellow]{profile}[/yellow]",
            title="[bold green]Starting Android Builder Pipeline[/bold green]",
            border_style="green",
        )
    )

    config_mgr = ConfigManager()

    # Pre-flight check
    is_valid, errors = config_mgr.validate_environment(drive_folder_id)
    if not is_valid:
        console.print("\n[bold red]✖ Configuration Error:[/bold red]")
        for err in errors:
            console.print(f"  [red]•[/red] {err}")
        console.print(f"\n{config_mgr.get_setup_guide()}")
        raise typer.Exit(code=1)

    pipeline = BuildPipeline(
        project_dir=target_dir,
        config_manager=config_mgr,
        profile=profile,
        drive_folder_id=drive_folder_id,
    )

    upload_progress = Progress(
        TextColumn("[bold blue]{task.description}"),
        BarColumn(),
        "[progress.percentage]{task.percentage:>3.0f}%",
        TimeRemainingColumn(),
    )
    upload_task_id = None

    def status_cb(stage: str, msg: str) -> None:
        if stage == "error":
            console.print(f"[bold red]✖ [{stage.upper()}] {msg}[/bold red]")
        elif stage == "success":
            console.print(f"[bold green]✔ [{stage.upper()}] {msg}[/bold green]")
        else:
            console.print(f"[bold cyan]▶ [{stage.upper()}][/bold cyan] {msg}")

    def log_cb(line: str) -> None:
        console.print(f"  [dim]{line}[/dim]")

    def progress_cb(percent: float) -> None:
        nonlocal upload_task_id
        if upload_task_id is None:
            upload_task_id = upload_progress.add_task("Uploading APK to Drive...", total=100.0)
            upload_progress.start()
        upload_progress.update(upload_task_id, completed=percent)
        if percent >= 100.0:
            upload_progress.stop()

    def prompt_cb(field_name: str, default_val: str) -> str:
        return typer.prompt(f"Enter {field_name}", default=default_val)

    # Run async pipeline
    result = asyncio.run(
        pipeline.execute(
            status_callback=status_cb,
            log_callback=log_cb,
            progress_callback=progress_cb,
            prompt_callback=prompt_cb,
        )
    )

    if not result.success:
        console.print(
            Panel(
                f"[bold red]Pipeline Failed:[/bold red] {result.error_message}",
                title="[bold red]Build Error[/bold red]",
                border_style="red",
            )
        )
        raise typer.Exit(code=1)

    # Success Summary
    summary_text = (
        f"[bold green]✔ Build & Upload Completed Successfully![/bold green]\n\n"
        f"• [bold]Project:[/bold]      {result.metadata.name if result.metadata else 'N/A'}\n"
        f"• [bold]Version:[/bold]      {result.metadata.version if result.metadata else 'N/A'}\n"
        f"• [bold]Output File:[/bold]  {result.renamed_apk_path.name if result.renamed_apk_path else 'N/A'}\n"
        f"• [bold]Duration:[/bold]     {result.duration_seconds:.1f}s\n"
    )
    if result.upload_result and result.upload_result.web_view_link:
        summary_text += f"• [bold]Drive Link:[/bold]   [link={result.upload_result.web_view_link}]{result.upload_result.web_view_link}[/link]\n"

    console.print(
        Panel(
            summary_text,
            title="[bold green]Success Summary[/bold green]",
            border_style="green",
        )
    )


@app.command()
def doctor() -> None:
    """Check configuration files, OAuth & Service Account credentials, and system tool dependencies."""
    console.print(
        Panel(
            "[bold]Checking Android Builder environment & dependencies...[/bold]",
            title="[bold cyan]Android Builder Doctor[/bold cyan]",
            border_style="cyan",
        )
    )

    config_mgr = ConfigManager()
    table = Table(show_header=True, header_style="bold magenta")
    table.add_column("Component", style="dim", width=26)
    table.add_column("Path / Resource", style="cyan")
    table.add_column("Status", width=18)

    # 1. Config directory
    if config_mgr.config_dir.is_dir():
        table.add_row("Config Directory", str(config_mgr.config_dir), "[green]✔ Present[/green]")
    else:
        table.add_row("Config Directory", str(config_mgr.config_dir), "[yellow]Missing[/yellow]")

    # 2. Config TOML
    if config_mgr.config_file.is_file():
        cfg = config_mgr.load_config()
        folder_id = cfg.drive_folder_id or "[red]Empty[/red]"
        table.add_row("Config File", f"{config_mgr.config_file} (Folder ID: {folder_id})", "[green]✔ Present[/green]")
    else:
        table.add_row("Config File", str(config_mgr.config_file), "[red]✖ Missing[/red]")

    # 3. OAuth Client Credentials
    if config_mgr.oauth_client_file.is_file():
        table.add_row("OAuth 2.0 Client", str(config_mgr.oauth_client_file), "[green]✔ Present[/green]")
    else:
        table.add_row("OAuth 2.0 Client", str(config_mgr.oauth_client_file), "[dim]Optional (Personal Drive)[/dim]")

    # 4. OAuth User Token
    if config_mgr.oauth_token_file.is_file():
        table.add_row("OAuth 2.0 User Token", str(config_mgr.oauth_token_file), "[green]✔ Authenticated[/green]")
    else:
        table.add_row("OAuth 2.0 User Token", str(config_mgr.oauth_token_file), "[dim]Not logged in (run 'ab auth login')[/dim]")

    # 5. Service Account Key
    if config_mgr.credentials_file.is_file():
        table.add_row("Service Account Key", str(config_mgr.credentials_file), "[green]✔ Present[/green]")
    else:
        table.add_row("Service Account Key", str(config_mgr.credentials_file), "[dim]Optional (Shared Drives)[/dim]")

    # 6. Node / npx
    from android_builder.core.env import get_execution_env, resolve_executable

    exec_env = get_execution_env()
    node_path = resolve_executable("node", exec_env)
    npx_path = resolve_executable("npx", exec_env)

    if node_path:
        table.add_row("Node.js Runtime", node_path, "[green]✔ Installed[/green]")
    else:
        table.add_row("Node.js Runtime", "node in PATH", "[red]✖ Missing[/red]")

    if npx_path:
        table.add_row("Node npx Tool", npx_path, "[green]✔ Installed[/green]")
    else:
        table.add_row("Node npx Tool", "npx in PATH", "[red]✖ Missing[/red]")

    # 7. EAS CLI
    eas_installed = False
    try:
        npx_cmd = npx_path or "npx"
        res = subprocess.run([npx_cmd, "-y", "eas-cli", "--version"], capture_output=True, text=True, timeout=15, env=exec_env)
        if res.returncode == 0:
            eas_installed = True
            table.add_row("EAS CLI (via npx)", f"Version {res.stdout.strip()}", "[green]✔ Ready[/green]")
    except Exception:
        pass
    if not eas_installed:
        table.add_row("EAS CLI (via npx)", "eas-cli package", "[yellow]⚠ Not global/cached[/yellow]")

    # 8. Google Drive Connection
    if config_mgr.has_valid_auth_method and config_mgr.config_file.is_file():
        cfg = config_mgr.load_config()
        if cfg.drive_folder_id:
            uploader = GoogleDriveUploader(
                folder_id=cfg.drive_folder_id,
                credentials_file=config_mgr.credentials_file,
                oauth_client_file=config_mgr.oauth_client_file,
                oauth_token_file=config_mgr.oauth_token_file,
            )
            connected, msg = uploader.test_connection()
            if connected:
                table.add_row("Google Drive Access", cfg.drive_folder_id, "[green]✔ Accessible[/green]")
            else:
                table.add_row("Google Drive Access", cfg.drive_folder_id, f"[red]✖ Failed: {msg}[/red]")

    console.print(table)

    is_valid, errors = config_mgr.validate_environment()
    if not is_valid:
        console.print("\n[bold yellow]Setup Required:[/bold yellow]")
        console.print(config_mgr.get_setup_guide())


auth_app = typer.Typer(
    name="auth",
    help="Manage Google Drive authentication (OAuth 2.0 user login).",
)
app.add_typer(auth_app, name="auth")


@auth_app.command("login")
def auth_login() -> None:
    """Launch browser to authenticate with Google Drive via OAuth 2.0."""
    config_mgr = ConfigManager()
    if not config_mgr.oauth_client_file.is_file():
        console.print(
            f"[bold red]✖ Missing OAuth Client secrets file:[/bold red] {config_mgr.oauth_client_file}\n\n"
            "Please create an OAuth 2.0 Client ID (Desktop Application) in Google Cloud Console\n"
            f"and save the JSON credentials file at:\n  [cyan]{config_mgr.oauth_client_file}[/cyan]"
        )
        raise typer.Exit(code=1)

    console.print("[bold cyan]Opening browser to authorize Google Drive access...[/bold cyan]")
    uploader = GoogleDriveUploader(
        folder_id="",
        oauth_client_file=config_mgr.oauth_client_file,
        oauth_token_file=config_mgr.oauth_token_file,
    )
    try:
        uploader.login_oauth(log_callback=lambda msg: console.print(f"  [dim]{msg}[/dim]"))
        console.print(f"[bold green]✔ Successfully authenticated![/bold green] Token saved to: [cyan]{config_mgr.oauth_token_file}[/cyan]")
    except Exception as e:
        console.print(f"[bold red]✖ OAuth authentication failed:[/bold red] {e}")
        raise typer.Exit(code=1)


@auth_app.command("status")
def auth_status() -> None:
    """Show current Google Drive authentication details."""
    config_mgr = ConfigManager()
    console.print(
        Panel(
            f"• [bold]OAuth Client Secret:[/bold]  {'[green]Present[/green]' if config_mgr.has_oauth_client else '[yellow]Missing[/yellow]'} ({config_mgr.oauth_client_file})\n"
            f"• [bold]OAuth User Token:[/bold]     {'[green]Authenticated[/green]' if config_mgr.has_oauth_token else '[yellow]Not logged in[/yellow]'} ({config_mgr.oauth_token_file})\n"
            f"• [bold]Service Account Key:[/bold]  {'[green]Present[/green]' if config_mgr.has_service_account else '[yellow]Missing[/yellow]'} ({config_mgr.credentials_file})",
            title="[bold cyan]Google Drive Authentication Status[/bold cyan]",
            border_style="cyan",
        )
    )


@app.command("install-desktop")
def install_desktop() -> None:
    """Install system desktop shortcut (.desktop) and application icon."""
    from android_builder.core.desktop import install_desktop_entry

    res = install_desktop_entry()
    console.print(
        Panel(
            f"• [bold]Desktop Entry:[/bold] [green]{res['desktop_file']}[/green]\n"
            f"• [bold]App Icon:[/bold]      [green]{res['icon_file']}[/green]\n"
            f"• [bold]Exec Command:[/bold]  [cyan]{res['exec_cmd']}[/cyan]\n"
            f"• [bold]Desktop DB:[/bold]    {'[green]Updated[/green]' if res['database_updated'] else '[yellow]Not updated[/yellow]'}",
            title="[bold green]✓ Desktop Launcher Installed[/bold green]",
            border_style="green",
        )
    )
    console.print("[dim]Android Builder is now available in your application launcher and start menu.[/dim]")


@app.command()
def gui(
    host: str = typer.Option("127.0.0.1", "--host", "-h", help="Host address for UI"),
    port: int = typer.Option(8080, "--port", "-p", help="Port for UI"),
    native: bool = typer.Option(True, "--native/--browser", help="Open in native desktop window (default) or web browser"),
) -> None:
    """Launch the Android Builder GUI application."""
    from android_builder.gui.app import run_gui

    if native:
        console.print("[bold cyan]Launching Android Builder native desktop window...[/bold cyan]")
    else:
        console.print(f"[bold cyan]Launching Android Builder web UI on http://{host}:{port}...[/bold cyan]")
    run_gui(host=host, port=port, native=native)


if __name__ == "__main__":
    app()
