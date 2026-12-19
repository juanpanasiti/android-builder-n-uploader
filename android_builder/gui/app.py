"""NiceGUI desktop management interface for Android Builder."""

import asyncio
from dataclasses import dataclass
from datetime import datetime
import os
from pathlib import Path
import sys
from typing import Callable, Literal

# Ensure system PyGObject / GTK / WebKit bindings are discoverable on Linux
if sys.platform.startswith("linux"):
    candidates: list[str] = [
        f"/usr/lib/python{sys.version_info.major}.{sys.version_info.minor}/dist-packages",
        f"/usr/lib/python{sys.version_info.major}.{sys.version_info.minor}/site-packages",
    ]
    # On Debian/Ubuntu, /usr/lib/python3/dist-packages houses compiled .so for system Python (e.g. 3.12).
    # Only include it when running on a matching Python minor version to avoid C-extension ABI crashes.
    generic_dist = "/usr/lib/python3/dist-packages"
    if os.path.isdir(generic_dist):
        py_tag = f"cpython-{sys.version_info.major}{sys.version_info.minor}"
        gi_dir = Path(generic_dist) / "gi"
        if not gi_dir.exists() or any(py_tag in f.name for f in gi_dir.glob("_gi*.so")):
            candidates.append(generic_dist)

    for dist_dir in candidates:
        if os.path.isdir(dist_dir) and dist_dir not in sys.path:
            import site

            site.addsitedir(dist_dir)


from nicegui import app, ui

from android_builder import __version__
from android_builder.config.manager import ConfigManager
from android_builder.config.models import AppConfig, ProjectEntry, ProjectPreferences
from android_builder.core.desktop import install_desktop_entry
from android_builder.core.inspector import ProjectInspector
from android_builder.core.native_inspector import (
    NativeProjectInspector,
    NativeProjectMetadata,
    NativeVariantArtifact,
)
from android_builder.core.pipeline import NativeUploadRunner, PipelineResult
from android_builder.core.queue import BuildQueueManager, ProjectState


@dataclass
class UnifiedProjectItem:
    """Unified wrapper for Expo and native Android projects in the GUI list."""

    kind: Literal["expo", "native"]
    norm_path: str
    display_name: str
    pref: ProjectPreferences
    is_busy: bool
    expo_project: ProjectEntry | None = None
    native_project: NativeProjectMetadata | None = None


def build_unified_project_list(
    config: AppConfig,
    native_projects: list[NativeProjectMetadata],
    is_busy_fn: Callable[[str], bool],
) -> list[UnifiedProjectItem]:
    """Merge Expo and native projects and sort by (not favorite, order, display_name)."""
    items: list[UnifiedProjectItem] = []

    for proj in config.projects:
        norm_path = ConfigManager._normalize_project_path(proj.path)
        pref = config.project_preferences.get(norm_path, ProjectPreferences())
        display_name = proj.name or proj.slug or Path(proj.path).name
        items.append(
            UnifiedProjectItem(
                kind="expo",
                norm_path=norm_path,
                display_name=display_name,
                pref=pref,
                is_busy=is_busy_fn(norm_path),
                expo_project=proj,
            )
        )

    for native_proj in native_projects:
        norm_path = ConfigManager._normalize_project_path(native_proj.project_dir)
        pref = config.project_preferences.get(norm_path, ProjectPreferences())
        items.append(
            UnifiedProjectItem(
                kind="native",
                norm_path=norm_path,
                display_name=native_proj.name,
                pref=pref,
                is_busy=is_busy_fn(norm_path),
                native_project=native_proj,
            )
        )

    items.sort(
        key=lambda item: (
            not item.pref.favorite,
            item.pref.order if item.pref.order is not None else sys.maxsize,
            item.display_name.lower(),
        )
    )
    return items


def filter_visible_projects(
    items: list[UnifiedProjectItem],
    show_hidden: bool,
) -> tuple[list[UnifiedProjectItem], int]:
    """Filter projects for display, keeping hidden projects visible when active or toggled."""
    hidden_count = sum(1 for item in items if item.pref.hidden)
    visible = [item for item in items if not item.pref.hidden or show_hidden or item.is_busy]
    return visible, hidden_count


def get_group_paths(visible_items: list[UnifiedProjectItem], favorite: bool) -> list[str]:
    """Return ordered normalized paths for either the favorite or non-favorite group."""
    return [item.norm_path for item in visible_items if item.pref.favorite == favorite]


class GuiState:
    """Manages reactive state for the GUI."""

    def __init__(self) -> None:
        self.config_manager = ConfigManager()
        self.queue_manager = BuildQueueManager(self.config_manager)
        self.current_project_path: str = ""
        self.current_status: str = "Idle"
        self.show_hidden: bool = False
        self.log_widget: ui.log | None = None
        self.progress_widget: ui.linear_progress | None = None
        self.status_badge: ui.badge | None = None
        self.link_container: ui.column | None = None


@ui.page("/")
def create_ui() -> None:
    """Build the NiceGUI layout."""
    state = GuiState()
    client = ui.context.client

    # Apply dark mode and modern styling
    ui.dark_mode().enable()
    ui.query("body").style("background-color: #0f172a; font-family: 'Inter', system-ui, sans-serif;")

    # Header Bar
    with ui.header().classes("bg-slate-900 border-b border-slate-800 px-6 py-4 flex justify-between items-center"):
        with ui.row().classes("items-center gap-3"):
            ui.icon("android", size="2rem").classes("text-emerald-400")
            with ui.column().classes("gap-0"):
                ui.label("Android Builder").classes("text-xl font-bold text-slate-100")
                ui.label(f"v{__version__} • Automated EAS Builds & Drive Upload").classes("text-xs text-slate-400")

        with ui.row().classes("items-center gap-2"):
            initial_full_width = state.config_manager.load_config().gui_full_width

            def apply_container_width(full_width: bool) -> None:
                if full_width:
                    main_container.classes(remove="max-w-6xl")
                else:
                    main_container.classes(add="max-w-6xl")

            def toggle_width(e) -> None:
                full_width = bool(e.value)
                apply_container_width(full_width)
                cfg = state.config_manager.load_config()
                cfg.gui_full_width = full_width
                state.config_manager.save_config(cfg)

            width_switch = (
                ui.switch("Ancho variable", value=initial_full_width, on_change=toggle_width)
                .props("dense color=indigo")
                .classes("text-sm text-slate-300 mr-2")
            )
            width_switch.tooltip("Alternar entre ancho fijo (centrado) y ancho variable (completo)")

            def on_install_desktop() -> None:
                res = install_desktop_entry()
                ui.notify(f"Desktop launcher installed to {res['desktop_file']}", type="positive")

            ui.button(
                "Desktop Shortcut",
                icon="desktop_windows",
                on_click=on_install_desktop,
            ).props("flat color=purple")
            ui.button(
                "Environment Doctor",
                icon="health_and_safety",
                on_click=lambda: show_doctor_dialog(state),
            ).props("flat color=cyan")
            ui.button(
                "Global Settings",
                icon="settings",
                on_click=lambda: show_settings_dialog(state, refresh_projects),
            ).props("flat color=slate")

    # Main Container
    with ui.column().classes("w-full max-w-6xl mx-auto p-6 gap-6") as main_container:
        if initial_full_width:
            main_container.classes(remove="max-w-6xl")

        # Add Project Bar
        with ui.card().classes("w-full bg-slate-800/80 border border-slate-700/80 p-4 rounded-xl shadow-lg"):
            with ui.row().classes("w-full items-center gap-4"):
                ui.icon("folder_open", size="1.5rem").classes("text-indigo-400")
                path_input = (
                    ui.input(
                        label="Add Expo Project Directory Path",
                        placeholder="/home/user/Projects/my-app",
                    )
                    .classes("flex-grow")
                    .props("outlined dense")
                )

                def add_project_action() -> None:
                    raw_path = path_input.value.strip()
                    if not raw_path:
                        ui.notify("Please enter a project directory path", type="warning")
                        return

                    target = Path(raw_path).expanduser().resolve()
                    if not target.is_dir():
                        ui.notify(f"Directory does not exist: {target}", type="negative")
                        return

                    inspector = ProjectInspector(target)
                    meta = inspector.inspect()

                    state.config_manager.add_project(
                        path=str(target),
                        name=meta.name,
                        slug=meta.slug,
                    )
                    path_input.value = ""
                    ui.notify(f"Added '{meta.name or meta.slug}' ({target.name})", type="positive")
                    refresh_projects()

                ui.button("Add Project", icon="add", on_click=add_project_action).props("color=indigo")

        # Registered Projects List Section
        with ui.row().classes("w-full justify-between items-center"):
            with ui.row().classes("items-center gap-2"):
                ui.label("Registered Projects").classes("text-lg font-semibold text-slate-200")
                queue_count = len(state.queue_manager.queue)
                if queue_count > 0:
                    ui.badge(f"{queue_count} in queue", color="amber-700").classes("text-xs")
            with ui.row().classes("items-center gap-3"):
                def toggle_show_hidden(e) -> None:
                    state.show_hidden = bool(e.value)
                    refresh_projects()

                show_hidden_switch = ui.switch("Ver ocultos", value=state.show_hidden, on_change=toggle_show_hidden).props("dense color=indigo").classes("text-sm text-slate-300")
                ui.button(icon="refresh", on_click=lambda: refresh_projects()).props("flat dense round")

        projects_container = ui.column().classes("w-full gap-4")

        # Log & Progress Terminal Section (Persistent Card)
        with ui.card().classes("w-full bg-slate-900 border border-slate-800 p-4 rounded-xl shadow-xl"):
            with ui.row().classes("w-full justify-between items-center pb-2 border-b border-slate-800"):
                with ui.row().classes("items-center gap-2"):
                    ui.icon("terminal", size="1.25rem").classes("text-slate-400")
                    ui.label("Build Console Output").classes("font-semibold text-slate-300 text-sm")
                state.status_badge = ui.badge("Idle", color="slate").classes("text-xs px-2 py-1")

            state.progress_widget = ui.linear_progress(value=0.0, show_value=False).classes("w-full my-2")
            state.progress_widget.visible = False

            state.log_widget = ui.log(max_lines=1000).classes("w-full h-64 bg-black/60 rounded p-3 text-xs font-mono text-emerald-400 overflow-y-auto")
            state.log_widget.push("Android Builder console ready. Select a project above to start building.")

            state.link_container = ui.column().classes("w-full pt-2")

    def safe_ui_update() -> None:
        """Trigger UI refresh safely within client context."""
        try:
            with client:
                refresh_projects()
        except Exception:
            pass

    state.queue_manager.add_listener(safe_ui_update)

    async def run_native_upload(native_proj: NativeProjectMetadata, artifact: NativeVariantArtifact) -> None:
        """Upload a native Android APK artifact directly to Google Drive."""
        with client:
            if state.log_widget:
                state.log_widget.clear()
                state.log_widget.push(f"=== Starting upload for native project: {native_proj.name} ({artifact.variant_name}) ===")
            if state.link_container:
                state.link_container.clear()
            if state.progress_widget:
                state.progress_widget.visible = True
                state.progress_widget.set_value(0.0)
            if state.status_badge:
                state.status_badge.set_text("Uploading")
                state.status_badge.props("color=cyan")
            ui.notify(f"Starting upload for '{artifact.target_drive_name}'...", type="info")

        def log_cb(line: str) -> None:
            try:
                with client:
                    if state.log_widget:
                        state.log_widget.push(line)
            except Exception:
                pass

        def status_cb(stage: str, msg: str) -> None:
            try:
                with client:
                    state.current_status = f"{stage}: {msg}"
                    if state.status_badge:
                        if stage == "error":
                            state.status_badge.set_text("Error")
                            state.status_badge.props("color=red")
                        elif stage == "success":
                            state.status_badge.set_text("Success")
                            state.status_badge.props("color=emerald")
                        elif stage == "uploading":
                            state.status_badge.set_text("Uploading")
                            state.status_badge.props("color=cyan")
            except Exception:
                pass

        def progress_cb(percent: float) -> None:
            try:
                with client:
                    if state.progress_widget:
                        state.progress_widget.visible = True
                        state.progress_widget.set_value(percent / 100.0)
            except Exception:
                pass

        runner = NativeUploadRunner(config_manager=state.config_manager)

        result = await runner.upload(
            artifact=artifact,
            status_callback=status_cb,
            log_callback=log_cb,
            progress_callback=progress_cb,
        )

        with client:
            if result.success:
                ui.notify(f"Uploaded '{artifact.target_drive_name}' successfully!", type="positive")
                if state.link_container and result.upload_result and result.upload_result.web_view_link:
                    with state.link_container:
                        with ui.row().classes("items-center gap-2 p-2 bg-emerald-950/40 border border-emerald-800/60 rounded-lg"):
                            ui.icon("cloud_done", color="emerald")
                            ui.label(f"Uploaded APK: {result.upload_result.file_name}").classes("text-sm font-semibold text-emerald-300")
                            ui.link("Open in Google Drive", result.upload_result.web_view_link, new_tab=True).classes("text-sm text-cyan-400 font-bold underline ml-auto")
            else:
                ui.notify(f"Upload failed: {result.error_message}", type="negative")

    def render_org_controls(item: UnifiedProjectItem, group_paths: list[str]) -> None:
        """Render favorite, group-scoped reorder, and hide/unhide buttons for a project card."""
        idx = group_paths.index(item.norm_path) if item.norm_path in group_paths else -1

        def toggle_favorite(i: UnifiedProjectItem = item) -> None:
            state.config_manager.set_project_favorite(i.norm_path, not i.pref.favorite)
            refresh_projects()

        def move_up(i: UnifiedProjectItem = item, paths: list[str] = group_paths) -> None:
            if state.config_manager.reorder_project_group(paths, i.norm_path, -1):
                refresh_projects()

        def move_down(i: UnifiedProjectItem = item, paths: list[str] = group_paths) -> None:
            if state.config_manager.reorder_project_group(paths, i.norm_path, 1):
                refresh_projects()

        def toggle_hidden(i: UnifiedProjectItem = item) -> None:
            state.config_manager.set_project_hidden(i.norm_path, not i.pref.hidden)
            refresh_projects()

        fav_icon = "star" if item.pref.favorite else "star_border"
        fav_color = "amber" if item.pref.favorite else "grey"
        ui.button(icon=fav_icon, on_click=toggle_favorite).props(f"flat dense round color={fav_color}").tooltip(
            "Quitar de favoritos" if item.pref.favorite else "Marcar como favorito"
        )

        up_btn = ui.button(icon="arrow_upward", on_click=move_up).props("flat dense round color=grey").tooltip("Subir")
        if idx <= 0:
            up_btn.disable()

        down_btn = ui.button(icon="arrow_downward", on_click=move_down).props("flat dense round color=grey").tooltip("Bajar")
        if idx < 0 or idx >= len(group_paths) - 1:
            down_btn.disable()

        hide_icon = "visibility" if item.pref.hidden else "visibility_off"
        ui.button(icon=hide_icon, on_click=toggle_hidden).props("flat dense round color=grey").tooltip(
            "Mostrar proyecto" if item.pref.hidden else "Ocultar proyecto"
        )

    def render_native_project_card(
        native_proj: NativeProjectMetadata,
        item: UnifiedProjectItem,
        group_paths: list[str],
    ) -> None:
        """Render card for a pure native Android project."""
        card_classes = (
            "w-full bg-slate-800 border border-slate-700 p-4 rounded-xl flex flex-row items-center justify-between shadow-md hover:border-slate-600 transition-colors"
        )
        if item.pref.hidden:
            card_classes += " opacity-60 border-dashed"

        with projects_container:
            with ui.card().classes(card_classes):
                with ui.row().classes("items-center gap-4 flex-grow"):
                    # App Icon or fallback Avatar
                    if native_proj.icon_data_uri:
                        ui.image(native_proj.icon_data_uri).classes(
                            "w-12 h-12 rounded-xl object-cover bg-slate-900 border border-slate-700 shadow-sm"
                        )
                    else:
                        ui.avatar(icon="android", color="teal-600", text_color="white").classes(
                            "rounded-xl w-12 h-12"
                        )

                    with ui.column().classes("gap-1"):
                        with ui.row().classes("items-center gap-2"):
                            ui.label(native_proj.name).classes("font-bold text-slate-100 text-base")
                            ui.badge("Android Native", color="teal-700").classes("text-xs font-semibold")
                            if item.pref.hidden:
                                ui.badge("Oculto", color="slate-600").classes("text-xs")

                        ui.label(str(native_proj.project_dir)).classes("text-xs text-slate-400 font-mono")
                        if native_proj.variants:
                            variant_summary = ", ".join(
                                f"{v.variant_name}{' (Signed)' if v.is_signed else ''} (v{v.version_name})"
                                for v in native_proj.variants
                            )
                            ui.label(f"Detected APKs: {variant_summary}").classes("text-xs text-slate-400")

                with ui.row().classes("items-center gap-2"):
                    render_org_controls(item, group_paths)
                    if native_proj.variants:
                        for variant in native_proj.variants:
                            if variant.is_signed:
                                label = f"Subir {variant.variant_name.capitalize()} (Signed, v{variant.version_name})"
                                btn_props = "color=emerald"
                            else:
                                label = f"Subir {variant.variant_name.capitalize()} (v{variant.version_name})"
                                btn_props = "color=teal"

                            ui.button(
                                label,
                                icon="cloud_upload",
                                on_click=lambda p=native_proj, v=variant: run_native_upload(p, v),
                            ).props(btn_props)
                    else:
                        ui.badge("Sin APK generado en app/", color="slate-700").classes("text-xs px-2 py-1")

    def refresh_projects() -> None:
        """Rerender unified, sorted, and filtered project cards."""
        projects_container.clear()
        config = state.config_manager.load_config()

        native_projects: list[NativeProjectMetadata] = []
        if config.android_projects_dir.strip():
            native_projects = NativeProjectInspector.scan_directory(config.android_projects_dir)

        all_items = build_unified_project_list(config, native_projects, state.queue_manager.is_busy)
        visible_items, hidden_count = filter_visible_projects(all_items, state.show_hidden)

        show_hidden_switch.text = f"Ver ocultos ({hidden_count})" if hidden_count > 0 else "Ver ocultos"

        if not all_items:
            with projects_container:
                with ui.card().classes("w-full p-8 text-center bg-slate-800/40 border border-slate-700/50 rounded-xl"):
                    ui.icon("inventory_2", size="3rem").classes("text-slate-600 mx-auto mb-2")
                    ui.label("No projects found.").classes("text-slate-400 text-sm")
                    ui.label("Add an Expo project path above, or configure the Native Android Projects directory in Global Settings.").classes("text-slate-500 text-xs")
            return

        if not visible_items:
            with projects_container:
                with ui.card().classes("w-full p-8 text-center bg-slate-800/40 border border-slate-700/50 rounded-xl"):
                    ui.icon("visibility_off", size="3rem").classes("text-slate-600 mx-auto mb-2")
                    ui.label("All projects are hidden.").classes("text-slate-400 text-sm")
                    ui.label("Enable 'Ver ocultos' above to view or unhide them.").classes("text-slate-500 text-xs")
            return

        fav_paths = get_group_paths(visible_items, favorite=True)
        normal_paths = get_group_paths(visible_items, favorite=False)

        for item in visible_items:
            group_paths = fav_paths if item.pref.favorite else normal_paths
            if item.kind == "expo" and item.expo_project is not None:
                render_project_card(item.expo_project, item, group_paths)
            elif item.kind == "native" and item.native_project is not None:
                render_native_project_card(item.native_project, item, group_paths)

    def render_project_card(
        proj: ProjectEntry,
        item: UnifiedProjectItem,
        group_paths: list[str],
    ) -> None:
        """Render an individual project card with app icon, reactive status, and adaptive controls."""
        norm_path = state.queue_manager.normalize_path(proj.path)
        proj_state = state.queue_manager.get_state(norm_path)
        queue_pos = state.queue_manager.get_queue_position(norm_path)
        is_busy = state.queue_manager.is_busy(norm_path)

        inspector = ProjectInspector(proj.path)
        icon_data_uri = inspector.get_icon_data_uri()

        card_classes = "w-full bg-slate-800 border border-slate-700 p-4 rounded-xl flex flex-row items-center justify-between shadow-md hover:border-slate-600 transition-colors"
        if item.pref.hidden:
            card_classes += " opacity-60 border-dashed"

        with projects_container:
            with ui.card().classes(card_classes):
                with ui.row().classes("items-center gap-4 flex-grow"):
                    # App Icon or fallback Avatar
                    if icon_data_uri:
                        ui.image(icon_data_uri).classes("w-12 h-12 rounded-xl object-cover bg-slate-900 border border-slate-700 shadow-sm")
                    else:
                        ui.avatar(icon="smartphone", color="indigo-600", text_color="white").classes("rounded-xl w-12 h-12")

                    with ui.column().classes("gap-1"):
                        with ui.row().classes("items-center gap-2"):
                            ui.label(proj.name or proj.slug or Path(proj.path).name).classes("font-bold text-slate-100 text-base")
                            if proj.slug:
                                ui.badge(proj.slug, color="slate-700").classes("text-xs")
                            if item.pref.hidden:
                                ui.badge("Oculto", color="slate-600").classes("text-xs")

                            # Per-project status badge
                            if proj_state == ProjectState.QUEUED:
                                ui.badge(f"En cola #{queue_pos}", color="amber-700").classes("text-xs font-semibold")
                            elif proj_state == ProjectState.BUILDING:
                                ui.badge("Compilando (EAS)...", color="blue-600").classes("text-xs font-semibold animate-pulse")
                            elif proj_state == ProjectState.UPLOADING:
                                ui.badge("Subiendo a Drive...", color="cyan-600").classes("text-xs font-semibold animate-pulse")
                            elif proj_state == ProjectState.SUCCESS:
                                ui.badge("Éxito", color="emerald-700").classes("text-xs")
                            elif proj_state == ProjectState.ERROR:
                                ui.badge("Error", color="red-700").classes("text-xs")
                            elif proj_state == ProjectState.CANCELLED:
                                ui.badge("Cancelado", color="slate-600").classes("text-xs")

                        ui.label(proj.path).classes("text-xs text-slate-400 font-mono")
                        if proj.last_build:
                            ui.label(f"Last built: {proj.last_build[:19].replace('T', ' ')}").classes("text-xs text-slate-500")

                with ui.row().classes("items-center gap-2"):
                    render_org_controls(item, group_paths)
                    # Adaptive Action Buttons
                    if proj_state == ProjectState.QUEUED:
                        def cancel_queue_action(p=proj) -> None:
                            state.queue_manager.cancel(p.path)
                            ui.notify(f"Removed '{p.name or p.slug}' from queue", type="info")
                            refresh_projects()

                        ui.button("Cancelar Cola", icon="close", on_click=cancel_queue_action).props("color=amber outline")

                    elif proj_state in (ProjectState.BUILDING, ProjectState.UPLOADING):
                        def cancel_build_action(p=proj) -> None:
                            state.queue_manager.cancel(p.path)
                            ui.notify(f"Cancelling build for '{p.name or p.slug}'...", type="warning")
                            refresh_projects()

                        ui.button("Cancelar Build", icon="stop", on_click=cancel_build_action).props("color=red")

                    else:
                        def enqueue_build_action(p=proj) -> None:
                            start_or_queue_build(p)

                        ui.button("Build & Upload", icon="play_arrow", on_click=enqueue_build_action).props("color=emerald")

                    # Delete Button (disabled when busy)
                    def delete_action(path=proj.path) -> None:
                        state.config_manager.remove_project(path)
                        ui.notify("Project removed", type="info")
                        refresh_projects()

                    del_btn = ui.button(icon="delete", on_click=delete_action).props("flat color=red dense round")
                    if is_busy:
                        del_btn.disable()

    def start_or_queue_build(project: ProjectEntry) -> None:
        """Enqueue project for building and connect live callbacks."""
        norm_path = state.queue_manager.normalize_path(project.path)

        def log_cb(line: str) -> None:
            try:
                with client:
                    if state.log_widget:
                        state.log_widget.push(line)
            except Exception:
                pass

        def status_cb(job_state: ProjectState, msg: str) -> None:
            try:
                with client:
                    state.current_status = f"{job_state.value}: {msg}"
                    if state.status_badge:
                        if job_state == ProjectState.ERROR:
                            state.status_badge.set_text("Error")
                            state.status_badge.props("color=red")
                        elif job_state == ProjectState.SUCCESS:
                            state.status_badge.set_text("Success")
                            state.status_badge.props("color=emerald")
                        elif job_state == ProjectState.CANCELLED:
                            state.status_badge.set_text("Cancelled")
                            state.status_badge.props("color=slate")
                        elif job_state == ProjectState.UPLOADING:
                            state.status_badge.set_text("Uploading")
                            state.status_badge.props("color=cyan")
                        elif job_state == ProjectState.BUILDING:
                            state.status_badge.set_text("Building")
                            state.status_badge.props("color=blue")
                        else:
                            state.status_badge.set_text(job_state.value.capitalize())
                            state.status_badge.props("color=amber")
            except Exception:
                pass

        def progress_cb(percent: float) -> None:
            try:
                with client:
                    if state.progress_widget:
                        state.progress_widget.visible = True
                        state.progress_widget.set_value(percent / 100.0)
            except Exception:
                pass

        def completion_cb(result: PipelineResult) -> None:
            try:
                with client:
                    if result.cancelled:
                        ui.notify(f"Build cancelled for '{project.name or project.slug}'", type="info")
                    elif result.success:
                        ui.notify(f"Build succeeded for '{project.name or project.slug}'!", type="positive")
                        if state.link_container and result.upload_result and result.upload_result.web_view_link:
                            with state.link_container:
                                with ui.row().classes("items-center gap-2 p-2 bg-emerald-950/40 border border-emerald-800/60 rounded-lg"):
                                    ui.icon("cloud_done", color="emerald")
                                    ui.label(f"Uploaded APK: {result.upload_result.file_name}").classes("text-sm font-semibold text-emerald-300")
                                    ui.link("Open in Google Drive", result.upload_result.web_view_link, new_tab=True).classes("text-sm text-cyan-400 font-bold underline ml-auto")
                    else:
                        ui.notify(f"Build failed for '{project.name or project.slug}': {result.error_message}", type="negative")
            except Exception:
                pass

        # Clear log if worker was idle
        if not state.queue_manager.active_job:
            if state.log_widget:
                state.log_widget.clear()
                state.log_widget.push(f"=== Starting build for: {project.name or project.slug} ({project.path}) ===")
            if state.link_container:
                state.link_container.clear()
            if state.progress_widget:
                state.progress_widget.visible = True
                state.progress_widget.set_value(0.0)

        job = state.queue_manager.enqueue(
            project_path=norm_path,
            project_name=project.name,
            project_slug=project.slug,
            drive_folder_id=project.drive_folder_id,
            log_callback=log_cb,
            status_callback=status_cb,
            progress_callback=progress_cb,
            completion_callback=completion_cb,
        )

        if job is None:
            ui.notify(f"Project '{project.name or project.slug}' is already queued or building", type="warning")
            return

        queue_pos = state.queue_manager.get_queue_position(norm_path)
        if queue_pos and queue_pos > 0:
            ui.notify(f"Enqueued '{project.name or project.slug}' (Position #{queue_pos})", type="info")
        else:
            ui.notify(f"Starting build for '{project.name or project.slug}'...", type="info")

        refresh_projects()

    refresh_projects()


def show_doctor_dialog(state: GuiState) -> None:
    """Show modal with environment diagnostics and setup guidance."""
    with ui.dialog() as dialog, ui.card().classes("w-full max-w-2xl bg-slate-900 border border-slate-700 p-6 rounded-xl"):
        with ui.row().classes("w-full justify-between items-center border-b border-slate-800 pb-3"):
            with ui.row().classes("items-center gap-2"):
                ui.icon("health_and_safety", size="1.5rem").classes("text-cyan-400")
                ui.label("Environment Diagnostics").classes("text-lg font-bold text-slate-100")
            ui.button(icon="close", on_click=dialog.close).props("flat dense round")

        is_valid, errors = state.config_manager.validate_environment()
        if is_valid:
            with ui.row().classes("items-center gap-2 text-emerald-400 p-3 bg-emerald-950/30 rounded-lg w-full"):
                ui.icon("check_circle")
                auth_desc = "OAuth 2.0 User Token" if state.config_manager.has_oauth_token else ("OAuth 2.0 Client" if state.config_manager.has_oauth_client else "Service Account")
                ui.label(f"Configuration & Google Drive credentials ({auth_desc}) are valid!").classes("text-sm font-semibold")
        else:
            with ui.column().classes("w-full gap-2 p-3 bg-red-950/30 border border-red-800/40 rounded-lg"):
                with ui.row().classes("items-center gap-2 text-red-400"):
                    ui.icon("error")
                    ui.label("Setup Required:").classes("text-sm font-bold")
                for err in errors:
                    ui.label(f"• {err}").classes("text-xs text-red-300")

        # Auth Status Overview
        with ui.column().classes("w-full gap-1 p-3 bg-slate-800/50 rounded-lg border border-slate-700/60"):
            ui.label("Authentication Methods:").classes("text-xs font-bold text-slate-300")
            with ui.row().classes("items-center gap-2 text-xs"):
                ui.icon("key", size="1rem").classes("text-indigo-400")
                oauth_status = "Authenticated" if state.config_manager.has_oauth_token else ("Client present (run 'ab auth login')" if state.config_manager.has_oauth_client else "Missing")
                ui.label(f"OAuth 2.0: {oauth_status}").classes("text-slate-300")
            with ui.row().classes("items-center gap-2 text-xs"):
                ui.icon("badge", size="1rem").classes("text-cyan-400")
                sa_status = "Present" if state.config_manager.has_service_account else "Missing"
                ui.label(f"Service Account: {sa_status}").classes("text-slate-300")

        ui.label("Setup Instructions:").classes("text-sm font-semibold text-slate-300 mt-2")
        ui.code(state.config_manager.get_setup_guide(), language="text").classes("w-full text-xs")

        with ui.row().classes("w-full justify-end mt-2"):
            ui.button("Close", on_click=dialog.close).props("flat")

    dialog.open()


def show_settings_dialog(state: GuiState, on_save_callback) -> None:
    """Show modal to edit global settings."""
    config = state.config_manager.load_config()

    with ui.dialog() as dialog, ui.card().classes("w-full max-w-lg bg-slate-900 border border-slate-700 p-6 rounded-xl"):
        with ui.row().classes("w-full justify-between items-center border-b border-slate-800 pb-3"):
            with ui.row().classes("items-center gap-2"):
                ui.icon("settings", size="1.5rem").classes("text-indigo-400")
                ui.label("Global Settings").classes("text-lg font-bold text-slate-100")
            ui.button(icon="close", on_click=dialog.close).props("flat dense round")

        with ui.column().classes("w-full gap-4 my-2"):
            folder_input = ui.input("Default Google Drive Folder ID", value=config.drive_folder_id).props("outlined dense").classes("w-full")
            template_input = ui.input("Naming Template", value=config.naming_template).props("outlined dense").classes("w-full")
            android_dir_input = ui.input("Native Android Projects Directory", value=config.android_projects_dir, placeholder="/home/user/AndroidStudioProjects").props("outlined dense").classes("w-full")

        with ui.row().classes("w-full justify-end gap-2 mt-4"):
            ui.button("Cancel", on_click=dialog.close).props("flat")

            def save_settings() -> None:
                config.drive_folder_id = folder_input.value.strip()
                config.naming_template = template_input.value.strip() or "{slug}-v{version}.apk"
                config.android_projects_dir = android_dir_input.value.strip()
                state.config_manager.save_config(config)
                ui.notify("Settings saved", type="positive")
                dialog.close()
                on_save_callback()

            ui.button("Save", on_click=save_settings).props("color=indigo")

    dialog.open()


def run_gui(
    host: str = "127.0.0.1",
    port: int = 8080,
    native: bool = True,
    window_size: tuple[int, int] = (1200, 800),
) -> None:
    """Entrypoint to launch the NiceGUI app."""
    ui.run(
        host=host,
        port=port,
        native=native,
        window_size=window_size,
        title="Android Builder",
        reload=False,
        show=True,
    )
