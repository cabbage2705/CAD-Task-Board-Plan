from __future__ import annotations

import html
import mimetypes
from pathlib import Path
from typing import Callable
from urllib.parse import parse_qs
from wsgiref.simple_server import make_server

from app.manager import BoardManager
from ui.dashboard import DashboardRepository


class DashboardApp:
    def __init__(self, base_dir: Path | None = None) -> None:
        self.base_dir = Path(base_dir or Path(__file__).resolve().parent.parent)
        self.repo = DashboardRepository(self.base_dir)
        self.manager = BoardManager(self.base_dir)

    def __call__(
        self,
        environ: dict[str, object],
        start_response: Callable,
    ) -> list[bytes]:
        method = str(environ.get("REQUEST_METHOD", "GET")).upper()
        path = str(environ.get("PATH_INFO", "/")) or "/"
        query = parse_qs(str(environ.get("QUERY_STRING", "")), keep_blank_values=True)

        try:
            if path in {"/", "/board"}:
                return self._board_response(query, start_response)
            if path == "/static/dashboard.css":
                return self._static_response(start_response)
            if path.startswith("/tasks/"):
                return self._task_routes(path, method, start_response, query)
        except FileNotFoundError:
            return self._html_response(
                start_response,
                self._render_page(
                    title="Not Found",
                    body=(
                        "<section class='panel'><h1>Not Found</h1>"
                        "<p>The requested task or artifact was not found.</p></section>"
                    ),
                ),
                status="404 Not Found",
            )
        except ValueError as exc:
            return self._html_response(
                start_response,
                self._render_page(
                    title="Action Error",
                    body=(
                        "<section class='panel'><h1>Action Error</h1>"
                        f"<p>{html.escape(str(exc))}</p></section>"
                    ),
                ),
                status="409 Conflict",
            )

        return self._html_response(
            start_response,
            self._render_page(
                title="Not Found",
                body="<section class='panel'><h1>Not Found</h1><p>No route matched this request.</p></section>",
            ),
            status="404 Not Found",
        )

    def _task_routes(
        self,
        path: str,
        method: str,
        start_response: Callable,
        query: dict[str, list[str]],
    ) -> list[bytes]:
        parts = [part for part in path.split("/") if part]
        if len(parts) < 2:
            raise FileNotFoundError(path)

        task_id = parts[1]
        if len(parts) == 2:
            return self._task_detail_response(task_id, query, start_response)
        if len(parts) == 3 and parts[2] == "approval":
            if method == "GET":
                return self._approval_view_response(task_id, start_response)
            if method == "POST":
                return self._approve_task_response(task_id, start_response)
            return self._method_not_allowed(start_response)
        if len(parts) == 4 and parts[2] == "artifacts" and method == "GET":
            return self._artifact_detail_response(task_id, parts[3], start_response)
        if len(parts) == 4 and parts[2] == "download" and method == "GET":
            return self._download_artifact_response(task_id, parts[3], start_response)
        raise FileNotFoundError(path)

    def _board_response(
        self,
        query: dict[str, list[str]],
        start_response: Callable,
    ) -> list[bytes]:
        status_filter = ""
        if query.get("status"):
            status_filter = query["status"][0]
        rows = self.repo.list_board_rows(status_filter=status_filter or None)

        body = [self._nav(), "<section class='panel'>"]
        body.append("<h1>CAD Operator Dashboard</h1>")
        body.append(
            "<p class='muted'>Thin local-first board view for operating the CAD workflow.</p>"
        )
        body.append("<div class='filters'>")
        body.append(self._filter_link("All", "/board", active=not status_filter))
        for status in self.repo.available_status_filters():
            body.append(
                self._filter_link(
                    status,
                    f"/board?status={status}",
                    active=status_filter == status,
                )
            )
        body.append("</div>")
        body.append("<table class='data-table'>")
        body.append(
            "<thead><tr>"
            "<th>Task</th><th>Status</th><th>Owner</th><th>Step</th>"
            "<th>Release</th><th>Severity</th><th>Blockers</th><th>Updated</th>"
            "</tr></thead><tbody>"
        )
        if not rows:
            body.append(
                "<tr><td colspan='8' class='muted'>No tasks matched the selected filter.</td></tr>"
            )
        for row in rows:
            body.append(
                "<tr>"
                f"<td><a href='/tasks/{html.escape(row['task_id'])}'>{html.escape(row['task_id'])}</a>"
                f"<div class='subtle'>{html.escape(row['title'])}</div></td>"
                f"<td>{self._status_badge(row['status'])}</td>"
                f"<td>{html.escape(row['owner_agent'])}</td>"
                f"<td><span class='step'>{html.escape(row['current_step'])}</span></td>"
                f"<td>{self._release_badge(row['release_readiness'])}</td>"
                f"<td>{self._severity_badge(row['warning_severity_summary'])}</td>"
                f"<td>{row['blockers_count']}</td>"
                f"<td>{html.escape(row['updated_at'] or 'n/a')}</td>"
                "</tr>"
            )
        body.append("</tbody></table></section>")
        return self._html_response(
            start_response,
            self._render_page("Board", "".join(body)),
        )

    def _task_detail_response(
        self,
        task_id: str,
        query: dict[str, list[str]],
        start_response: Callable,
    ) -> list[bytes]:
        context = self.repo.load_task_context(task_id)
        task = context["task"]
        message = query.get("message", [""])[0]

        body = [self._nav()]
        if message:
            body.append(
                f"<section class='flash success'>{html.escape(message)}</section>"
            )
        body.append("<section class='panel'>")
        body.append(
            f"<div class='header-row'><h1>{html.escape(task.title)}</h1>"
            f"<div class='header-badges'>{self._status_badge(task.status)}"
            f"{self._release_badge(context['release_readiness'])}"
            f"{self._severity_badge(context['warning_severity_summary'])}</div></div>"
        )
        body.append("<dl class='meta-grid'>")
        body.append(self._meta_row("Task ID", html.escape(task.task_id)))
        body.append(self._meta_row("User goal", html.escape(task.user_goal)))
        body.append(self._meta_row("Owner", html.escape(task.owner_agent)))
        body.append(self._meta_row("Current step", html.escape(task.current_step)))
        body.append(self._meta_row("Retry count", str(task.retry_count)))
        body.append(self._meta_row("Updated at", html.escape(context["updated_at"] or "n/a")))
        body.append(self._meta_row("Required inputs", self._list_or_placeholder(task.required_inputs)))
        body.append(self._meta_row("Missing inputs", self._list_or_placeholder(task.missing_inputs)))
        body.append(self._meta_row("Last error", html.escape(task.last_error or "None")))
        body.append(self._meta_row("Warning severity", html.escape(context["warning_severity_text"])))
        body.append(self._meta_row("Release blockers", self._list_or_placeholder(context["release_blockers"])))
        body.append(self._meta_row("Known limitations", self._list_or_placeholder(context["known_limitations"])))
        body.append("</dl>")
        body.append(
            f"<p><a class='button secondary' href='/tasks/{html.escape(task.task_id)}/approval'>Open approval actions</a></p>"
        )
        body.append("</section>")
        body.append(self._artifact_sections(context))
        body.append(self._handoff_history(task))

        return self._html_response(
            start_response,
            self._render_page(task.title, "".join(body)),
        )

    def _artifact_detail_response(
        self,
        task_id: str,
        artifact_name: str,
        start_response: Callable,
    ) -> list[bytes]:
        context = self.repo.load_task_context(task_id)
        task = context["task"]
        detail = self.repo.load_artifact_view(task_id, artifact_name)

        body = [self._nav(), "<section class='panel'>"]
        body.append(
            f"<div class='header-row'><h1>{html.escape(detail['artifact_name'])}</h1>"
            f"<div class='header-badges'>{self._release_badge(context['release_readiness'])}"
            f"{self._severity_badge(context['warning_severity_summary'])}</div></div>"
        )
        body.append(
            f"<p class='muted'>Task: <a href='/tasks/{html.escape(task.task_id)}'>{html.escape(task.task_id)}</a></p>"
        )
        if detail["exists"]:
            body.append(
                f"<p><a class='button secondary' href='{html.escape(detail['download_url'])}'>Download artifact</a></p>"
            )
        else:
            body.append(
                f"<p class='warning-box'>{html.escape(detail['missing_reason'])}</p>"
            )

        if detail["kind"] == "json":
            body.append("<h2>JSON payload</h2>")
            body.append(
                f"<pre class='code-block'>{html.escape(str(detail.get('text', '')))}</pre>"
            )
        elif detail["kind"] == "markdown":
            body.append("<h2>Markdown</h2>")
            body.append(
                f"<pre class='markdown-block'>{html.escape(str(detail.get('text', '')))}</pre>"
            )
        elif detail["kind"] == "csv":
            body.append("<h2>CSV table</h2>")
            body.append(self._csv_table(detail.get("rows", [])))
        elif detail["kind"] == "binary":
            body.append("<h2>Binary artifact</h2>")
            body.append(f"<p>File size: {detail.get('size_bytes', 0)} bytes</p>")
        else:
            body.append("<h2>Artifact unavailable</h2>")
            body.append("<p>The file was not generated for this package.</p>")
        body.append("</section>")
        body.append(self._artifact_sections(context))

        return self._html_response(
            start_response,
            self._render_page(detail["artifact_name"], "".join(body)),
        )

    def _approval_view_response(
        self,
        task_id: str,
        start_response: Callable,
    ) -> list[bytes]:
        context = self.repo.load_task_context(task_id)
        task = context["task"]
        approval = context["approval"]

        body = [self._nav(), "<section class='panel'>"]
        body.append(
            f"<div class='header-row'><h1>Approval actions</h1>"
            f"<div class='header-badges'>{self._status_badge(task.status)}"
            f"{self._release_badge(context['release_readiness'])}</div></div>"
        )
        body.append(f"<p><strong>Task:</strong> <a href='/tasks/{html.escape(task.task_id)}'>{html.escape(task.task_id)}</a></p>")
        body.append(f"<p><strong>Current step:</strong> {html.escape(task.current_step)}</p>")
        body.append(f"<p><strong>Release blockers:</strong> {len(context['release_blockers'])}</p>")
        body.append(f"<p>{html.escape(approval['reason'])}</p>")
        if approval["can_approve"]:
            body.append(
                f"<form method='post' action='/tasks/{html.escape(task.task_id)}/approval'>"
                f"<button class='button primary' type='submit'>{html.escape(approval['label'])}</button>"
                "</form>"
            )
        else:
            body.append(
                f"<button class='button disabled' type='button' disabled>{html.escape(approval['label'])}</button>"
            )
        body.append("</section>")
        return self._html_response(
            start_response,
            self._render_page("Approval actions", "".join(body)),
        )

    def _approve_task_response(
        self,
        task_id: str,
        start_response: Callable,
    ) -> list[bytes]:
        task = self.manager.approve_task(task_id)
        return self._redirect(
            start_response,
            f"/tasks/{task.task_id}?message=Approval+recorded",
        )

    def _download_artifact_response(
        self,
        task_id: str,
        artifact_name: str,
        start_response: Callable,
    ) -> list[bytes]:
        safe_name = Path(artifact_name).name
        if safe_name != artifact_name:
            raise FileNotFoundError(artifact_name)
        artifact_path = self.repo.store.artifacts_dir / task_id / safe_name
        if not artifact_path.exists():
            raise FileNotFoundError(artifact_name)
        content_type, _ = mimetypes.guess_type(str(artifact_path))
        if not content_type:
            content_type = "application/octet-stream"
        data = artifact_path.read_bytes()
        start_response(
            "200 OK",
            [
                ("Content-Type", content_type),
                ("Content-Length", str(len(data))),
                ("Content-Disposition", f"inline; filename={artifact_path.name}"),
            ],
        )
        return [data]

    def _static_response(self, start_response: Callable) -> list[bytes]:
        css_path = self.base_dir / "ui" / "static" / "dashboard.css"
        data = css_path.read_bytes()
        start_response(
            "200 OK",
            [
                ("Content-Type", "text/css; charset=utf-8"),
                ("Content-Length", str(len(data))),
            ],
        )
        return [data]

    def _method_not_allowed(self, start_response: Callable) -> list[bytes]:
        return self._html_response(
            start_response,
            self._render_page(
                title="Method Not Allowed",
                body="<section class='panel'><h1>Method Not Allowed</h1></section>",
            ),
            status="405 Method Not Allowed",
        )

    def _artifact_sections(self, context: dict[str, object]) -> str:
        sections = [
            ("Native CAD files", context["artifacts"]["native_files"]),
            ("Review files", context["artifacts"]["review_files"]),
            ("PDF files", context["artifacts"]["pdf_files"]),
            ("Packet files", context["artifacts"]["packet_files"]),
            ("Additional files", context["artifacts"]["additional_files"]),
        ]
        body = ["<section class='panel'>", "<h2>Artifacts and packets</h2>"]
        for title, entries in sections:
            body.append(f"<h3>{html.escape(title)}</h3>")
            body.append("<ul class='artifact-list'>")
            if not entries:
                body.append("<li class='muted'>Unavailable.</li>")
            for entry in entries:
                if entry["exists"]:
                    body.append(
                        "<li>"
                        f"<a href='{html.escape(entry['detail_url'])}'>{html.escape(entry['name'])}</a>"
                        f" <span class='subtle'>({entry['size_bytes']} bytes)</span>"
                        f" <a class='minor-link' href='{html.escape(entry['download_url'])}'>download</a>"
                        "</li>"
                    )
                else:
                    body.append(
                        f"<li>{html.escape(entry['name'])} <span class='muted'>unavailable</span></li>"
                    )
            body.append("</ul>")
        body.append("<h3>Diagnostics</h3>")
        body.append("<ul class='artifact-list'>")
        body.append(
            f"<li>Release readiness: {self._release_badge(str(context['release_readiness']))}</li>"
        )
        body.append(
            f"<li>Warning severity summary: {self._severity_badge(context['warning_severity_summary'])}</li>"
        )
        blockers = context["release_blockers"]
        body.append(
            f"<li>Warnings / blockers: {html.escape(', '.join(blockers) if blockers else 'none')}</li>"
        )
        body.append("</ul></section>")
        return "".join(body)

    def _handoff_history(self, task) -> str:
        body = ["<section class='panel'>", "<h2>Handoff history</h2>", "<table class='data-table'>"]
        body.append(
            "<thead><tr><th>Timestamp</th><th>From</th><th>To</th><th>Statuses</th><th>Step</th><th>Note</th></tr></thead><tbody>"
        )
        if not task.handoff_history:
            body.append("<tr><td colspan='6' class='muted'>No handoff events recorded.</td></tr>")
        for event in task.handoff_history:
            body.append(
                "<tr>"
                f"<td>{html.escape(str(event.get('timestamp', '')))}</td>"
                f"<td>{html.escape(str(event.get('from_agent', '')))}</td>"
                f"<td>{html.escape(str(event.get('to_agent', '')))}</td>"
                f"<td>{html.escape(str(event.get('from_status', '')))} -> {html.escape(str(event.get('to_status', '')))}</td>"
                f"<td>{html.escape(str(event.get('current_step', '')))}</td>"
                f"<td>{html.escape(str(event.get('note', '')))}</td>"
                "</tr>"
            )
        body.append("</tbody></table></section>")
        return "".join(body)

    def _csv_table(self, rows: list[dict[str, str]]) -> str:
        if not rows:
            return "<p class='muted'>No CSV rows were available.</p>"
        headers = list(rows[0].keys())
        body = ["<table class='data-table'><thead><tr>"]
        for header in headers:
            body.append(f"<th>{html.escape(header)}</th>")
        body.append("</tr></thead><tbody>")
        for row in rows:
            body.append("<tr>")
            for header in headers:
                body.append(f"<td>{html.escape(str(row.get(header, '')))}</td>")
            body.append("</tr>")
        body.append("</tbody></table>")
        return "".join(body)

    def _render_page(self, title: str, body: str) -> str:
        return (
            "<!doctype html>"
            "<html lang='en'>"
            "<head>"
            "<meta charset='utf-8'>"
            "<meta name='viewport' content='width=device-width, initial-scale=1'>"
            f"<title>{html.escape(title)} - CAD Dashboard</title>"
            "<link rel='stylesheet' href='/static/dashboard.css'>"
            "</head>"
            "<body><main class='shell'>"
            f"{body}"
            "</main></body></html>"
        )

    def _nav(self) -> str:
        return "<nav class='top-nav'><a href='/board'>Board</a></nav>"

    def _status_badge(self, status: str) -> str:
        return f"<span class='badge status-{html.escape(status)}'>{html.escape(status)}</span>"

    def _release_badge(self, release_readiness: str) -> str:
        normalized = html.escape(release_readiness or "unavailable")
        return f"<span class='badge release-{normalized}'>{normalized}</span>"

    def _severity_badge(self, summary: dict[str, object]) -> str:
        counts = self.repo.format_warning_summary(summary)
        if summary.get("has_blocking_warning"):
            css_class = "severity-blocking"
        elif summary.get("warning_count", 0):
            css_class = "severity-warning"
        else:
            css_class = "severity-info"
        return f"<span class='badge {css_class}'>{html.escape(counts)}</span>"

    def _filter_link(self, label: str, href: str, active: bool) -> str:
        css_class = "filter-link active" if active else "filter-link"
        return f"<a class='{css_class}' href='{html.escape(href)}'>{html.escape(label)}</a>"

    def _meta_row(self, label: str, value: str) -> str:
        return f"<dt>{html.escape(label)}</dt><dd>{value}</dd>"

    def _list_or_placeholder(self, values: list[str]) -> str:
        if not values:
            return "<span class='muted'>none</span>"
        return ", ".join(html.escape(str(item)) for item in values)

    def _html_response(
        self,
        start_response: Callable,
        payload: str,
        status: str = "200 OK",
    ) -> list[bytes]:
        data = payload.encode("utf-8")
        start_response(
            status,
            [
                ("Content-Type", "text/html; charset=utf-8"),
                ("Content-Length", str(len(data))),
            ],
        )
        return [data]

    def _redirect(self, start_response: Callable, location: str) -> list[bytes]:
        start_response(
            "303 See Other",
            [("Location", location), ("Content-Length", "0")],
        )
        return [b""]


def create_dashboard_app(base_dir: Path | None = None) -> DashboardApp:
    return DashboardApp(base_dir=base_dir)


def serve(base_dir: Path | None = None, host: str = "127.0.0.1", port: int = 8787) -> None:
    app = create_dashboard_app(base_dir=base_dir)
    with make_server(host, port, app) as server:
        print(f"CAD operator dashboard listening on http://{host}:{port}")
        server.serve_forever()
