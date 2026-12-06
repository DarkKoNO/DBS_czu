"""Transaction pages: the timeline of a two-session scenario and a live console with sessions A and B."""
from __future__ import annotations

import html

from nicegui import run, ui

from ..content import markdown
from ..db.engine import LiveSession, SQLError, StatementResult, changes_data, format_value, strip_marks
from ..tables import StepResult
from .buttons import st_button
from .context import PageContext
from .copies import get_copy, reset_button
from .result_table import table_html
from .sql_editor import show_results

SESSION_CLASS = {"A": "tx-a", "B": "tx-b"}


def _result_cell(ctx: PageContext, r: StepResult, number: int) -> str:
    out = _plain_result(ctx, r)
    if r.waited_until is not None:      # PostgreSQL: waited for the lock, finished after another step
        text = ctx.t("tx.waited", n=r.waited_until) if r.waited_until > number else ctx.t("tx.waited_short")
        return f'<div class="tx-waited">⏳ {html.escape(text)}</div>{out}'
    return out


def _plain_result(ctx: PageContext, r: StepResult) -> str:
    if r.error:
        if r.locked:
            return f'<span class="tx-locked">⏳ {html.escape(ctx.t("tx.locked"))}</span>'
        text = r.error
        if "deadlock detected" in text:        # DETAIL lists process and transaction numbers: noise here
            text = text.splitlines()[0]
        return f'<span class="tx-error">{html.escape(text)}</span>'
    if r.data is not None:
        if len(r.data.columns) == 1 and len(r.data.rows) == 1:
            return f'<span class="tx-value">→ {html.escape(table_value(r.data.rows[0][0]))}</span>'
        return table_html(r.data, empty_text=ctx.t("result.empty"))
    msg = ctx.t("result.affected", n=r.rowcount) if r.rowcount is not None and r.rowcount >= 0 else "OK"
    return f'<span class="tx-msg">{html.escape(msg)}</span>'


def table_value(v) -> str:
    text = format_value(v)
    return "NULL" if text is None else text


def render_timeline(ctx: PageContext, timeline: list[StepResult]) -> None:
    """Table: step | session | command | result | explanation (as in the study material)."""
    two = len({r.step.session for r in timeline}) > 1
    head = [ctx.t("tx.step")] + ([ctx.t("tx.session")] if two else []) + \
           [ctx.t("tx.command"), ctx.t("tx.result"), ctx.t("tx.note")]
    parts = ['<div class="rt-wrap"><table class="rt tx-timeline"><thead><tr>']
    parts += [f"<th>{html.escape(h)}</th>" for h in head]
    parts.append("</tr></thead><tbody>")
    for i, r in enumerate(timeline, 1):
        cls = SESSION_CLASS[r.step.session]
        parts.append(f'<tr class="{cls}"><td class="num">{i}</td>')
        if two:
            parts.append(f'<td><span class="tx-badge {cls}">{r.step.session}</span></td>')
        parts.append(f'<td class="tx-cmd"><pre class="sql-code tx-sql">{markdown.sql_to_html(r.step.sql)}</pre></td>')
        parts.append(f"<td>{_result_cell(ctx, r, i)}</td>")
        note = markdown.render(ctx.tr(r.step.note)).strip().removeprefix("<p>").removesuffix("</p>") \
            if r.step.note else ""
        parts.append(f"<td>{note}</td></tr>")
    parts.append("</tbody></table></div>")
    if two:
        ui.label(ctx.t("tx.timeline")).classes("rt-caption")
    ui.html("".join(parts), sanitize=False).classes("w-full")


class _SessionPane:
    def __init__(self, console: "TwoSessionConsole", name: str, sql: str) -> None:
        self.console, self.name = console, name
        ctx = console.ctx
        self.session: LiveSession | None = None
        with ui.column().classes(f"tx-pane {SESSION_CLASS[name]} gap-1 min-w-0"):
            with ui.row().classes("items-center gap-2"):
                ui.html(f'<span class="tx-badge {SESSION_CLASS[name]}">{name}</span>', sanitize=False)
                ui.label(ctx.t("tx.session_n", s=name)).classes("font-medium")
                self.status = ui.badge(ctx.t("tx.autocommit")).props("outline color=grey-7")
            language = "PostgreSQL" if ctx.engine.name == "postgres" else "SQLite"
            self.editor = ui.codemirror(sql, language=language, theme="basicDark" if ctx.dark else "basicLight",
                                        line_wrapping=True, keymap={"Mod-Enter": self.run}) \
                .classes("w-full border rounded").style("height:140px; resize: vertical; overflow: hidden")
            st_button(ctx.t("editor.run"), "play_arrow", self.run, kind="primary")
            self.output = ui.column().classes("w-full gap-1")

    def _show_waiting(self) -> None:
        """The command has been running for a while: most likely it waits for a lock of the other session."""
        with self.output:
            ui.label("⏳ " + self.console.ctx.t("tx.waiting")).classes("text-sm text-orange-9 tx-waiting")

    def _set_status(self) -> None:
        in_tx = self.session is not None and self.session.in_transaction
        ctx = self.console.ctx
        self.status.text = ctx.t("tx.in_tx") if in_tx else ctx.t("tx.autocommit")
        self.status.props(f"color={'orange-8' if in_tx else 'grey-7'}")

    async def run(self) -> None:
        ctx = self.console.ctx
        sql = self.editor.value or ""
        self.output.clear()
        if not sql.strip():
            return
        results: list[StatementResult] | None = None
        error: SQLError | None = None
        try:
            if self.session is None:
                sandbox = await self.console.scratch()
                if sandbox is None:             # the error is already shown
                    return
                self.session = await run.io_bound(ctx.engine.open_session, sandbox)
            waiting = ui.timer(0.6, lambda: self._show_waiting(), once=True)
            try:
                results = await run.io_bound(self.session.run, sql)
            finally:
                waiting.cancel()
        except SQLError as e:
            error = e
        self.output.clear()
        done = results if results is not None else (error.results if error else [])
        show_results(ctx, self.output, done, error)
        if error is not None and getattr(error, "locked", False):
            with self.output:
                ui.label(ctx.t("tx.locked_hint")).classes("text-sm text-orange-9")
        if any(changes_data(r.sql) for r in done):
            ctx.data_changed()
        self._set_status()

    def close(self) -> None:
        if self.session is not None:
            try:
                self.session.close()
            except Exception:       # connection already gone
                pass
            self.session = None
        self._set_status()
        self.output.clear()


class TwoSessionConsole:
    """Two live sessions on the user's lasting copy of the example; transactions survive between runs."""

    def __init__(self, ctx: PageContext, copy_key: str, sql_a: str = "", sql_b: str = "") -> None:
        self.ctx = ctx
        self.copy_key = copy_key
        self.sandbox = None           # the copy of the example (the teaching database is read-only)
        ui.label(ctx.t("tx.try_info")).classes("text-xs text-grey-7")
        with ui.element("div").classes("tx-console w-full"):
            self.panes = [_SessionPane(self, "A", sql_a), _SessionPane(self, "B", sql_b)]
        with ui.row().classes("items-center gap-2"):
            st_button(ctx.t("tx.close"), "close", self.close_all)
            # Reset database ends both sessions first (their transactions are rolled back)
            reset_button(ctx, copy_key, before_reset=self.close_sessions)
        ui.context.client.on_disconnect(self.close_quietly)

    async def scratch(self):
        """The copy both sessions share (made on the first run, it stays)."""
        copy = await get_copy(self.ctx, self.copy_key)
        if copy is not None:
            self.sandbox = copy
            self.ctx.data_changed()         # table windows show the copy
        return copy

    def close_sessions(self) -> None:
        for p in self.panes:
            p.close()

    def close_quietly(self) -> None:
        for p in self.panes:
            if p.session is not None:
                try:
                    p.session.close()
                except Exception:
                    pass
                p.session = None

    def close_all(self) -> None:
        for p in self.panes:
            p.close()
        ui.notify(self.ctx.t("tx.closed"), type="info", position="bottom", timeout=1500)


def steps_sql(steps, session: str) -> str:
    """The first block of consecutive steps of the session – the rest (e.g. COMMIT) the student types."""
    out: list[str] = []
    for st in steps:
        if st.session == session:
            out.append(strip_marks(st.sql))
        elif out:
            break
    return "\n".join(out)
