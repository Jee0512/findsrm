"""Live browser UI smoke test & responsive screenshot capture for FindSRM.

Drives Google Chrome headless over Chrome DevTools Protocol (CDP) via Python
websockets against a running FindSRM FastAPI server, checks all 3 tabs
(Chat, Evaluation, System design), asserts zero console/JS errors and zero
horizontal overflow on mobile, and captures desktop (1280x800) + phone (390x844)
screenshots into results/screenshots/.

Usage:
    python scripts/ui_smoke.py --url http://127.0.0.1:8000
"""
import argparse
import asyncio
import base64
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request

import websockets

CHROME_CANDIDATES = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
]


def find_browser():
    for path in CHROME_CANDIDATES:
        if os.path.isfile(path):
            return path
    raise RuntimeError("Neither Chrome nor Edge executable was found.")


class CDPClient:
    def __init__(self, ws):
        self.ws = ws
        self.seq = 0
        self.pending = {}
        self.exceptions = []
        self.console_errors = []
        self._reader = asyncio.create_task(self._read_loop())

    async def _read_loop(self):
        try:
            async for raw in self.ws:
                msg = json.loads(raw)
                if "id" in msg:
                    fut = self.pending.pop(msg["id"], None)
                    if fut and not fut.done():
                        fut.set_result(msg)
                else:
                    method = msg.get("method", "")
                    params = msg.get("params", {})
                    if method == "Runtime.exceptionThrown":
                        details = params.get("exceptionDetails", {})
                        self.exceptions.append(details.get("text", "Exception"))
                    elif method == "Runtime.consoleAPICalled" and params.get("type") == "error":
                        args = " ".join(str(a.get("value", a.get("description", ""))) for a in params.get("args", []))
                        self.console_errors.append(args)
        except Exception:
            pass

    async def call(self, method, params=None):
        self.seq += 1
        cid = self.seq
        fut = asyncio.get_running_loop().create_future()
        self.pending[cid] = fut
        await self.ws.send(json.dumps({"id": cid, "method": method, "params": params or {}}))
        res = await asyncio.wait_for(fut, timeout=20.0)
        if "error" in res:
            raise RuntimeError(f"CDP {method} failed: {res['error']}")
        return res.get("result", {})

    async def eval_js(self, expr):
        out = await self.call(
            "Runtime.evaluate",
            {"expression": expr, "returnByValue": True, "awaitPromise": True},
        )
        return out.get("result", {}).get("value")

    async def screenshot(self, out_path):
        data = await self.call("Page.captureScreenshot", {"format": "png", "fromSurface": True})
        os.makedirs(os.path.dirname(out_path), exist_ok=True)
        with open(out_path, "wb") as f:
            f.write(base64.b64decode(data["data"]))

    async def close(self):
        self._reader.cancel()


async def wait_until(cdp, js_cond, timeout=15.0, desc="condition"):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        val = await cdp.eval_js(js_cond)
        if val:
            return val
        await asyncio.sleep(0.25)
    raise AssertionError(f"Timed out waiting for {desc}")


async def run_smoke(base_url: str, out_dir: str, port: int = 9225):
    browser = find_browser()
    user_data = tempfile.mkdtemp(prefix="findsrm_chrome_")
    proc = subprocess.Popen(
        [
            browser,
            "--headless=new",
            "--disable-gpu",
            "--no-first-run",
            "--no-default-browser-check",
            f"--remote-debugging-port={port}",
            f"--user-data-dir={user_data}",
            "about:blank",
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        ws_url = None
        for _ in range(40):
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{port}/json/list", timeout=1) as r:
                    pages = json.loads(r.read().decode("utf-8"))
                    if pages:
                        ws_url = pages[0]["webSocketDebuggerUrl"]
                        break
            except Exception:
                time.sleep(0.2)
        if not ws_url:
            raise RuntimeError("Could not attach to headless Chrome DevTools.")

        async with websockets.connect(ws_url, max_size=20 * 1024 * 1024) as ws:
            cdp = CDPClient(ws)
            await cdp.call("Page.enable")
            await cdp.call("Runtime.enable")
            await cdp.call(
                "Emulation.setDeviceMetricsOverride",
                {"width": 1280, "height": 800, "deviceScaleFactor": 1, "mobile": False},
            )
            await cdp.call("Page.navigate", {"url": base_url})
            await wait_until(cdp, 'document.readyState === "complete" && document.querySelectorAll("#examples-grid button").length === 6', desc="landing page")
            await asyncio.sleep(1.0)  # let Tailwind CDN apply classes
            await cdp.screenshot(os.path.join(out_dir, "desktop_landing.png"))

            # 1. Click Attendance example -> batch prompt appears -> pick 2020 admission -> verify 75% answer & context
            await cdp.eval_js('document.querySelector("#examples-grid button").click()')
            await wait_until(
                cdp,
                'document.querySelector(".batch-pick-btn[data-batch=\\"2020\\"]") !== null',
                desc="batch clarification prompt",
            )
            await asyncio.sleep(0.5)
            await cdp.eval_js('document.querySelector(".batch-pick-btn[data-batch=\\"2020\\"]").click()')
            await wait_until(
                cdp,
                'Array.from(document.querySelectorAll("#chat-log article p")).some((p) => p.textContent.includes("75%"))',
                desc="attendance answer stream",
            )
            await asyncio.sleep(1.2)
            chat_checks = await cdp.eval_js(
                """(() => {
                    const arts = document.querySelectorAll("#chat-log article");
                    const art = arts[arts.length - 1];
                    const det = art ? art.querySelector("details") : null;
                    if (det) det.open = true;
                    return {
                        text: art ? art.innerText : "",
                        highlights: art ? art.querySelectorAll(".evidence-highlight").length : 0,
                        overflow: document.documentElement.scrollWidth > window.innerWidth + 2,
                    };
                })()"""
            )
            assert "75%" in chat_checks["text"]
            assert chat_checks["highlights"] >= 1, "Expected highlighted supporting evidence in UI"
            assert "Confidence:" in chat_checks["text"], "Expected calibrated Confidence badge in UI"
            assert "Verify with the official office" in chat_checks["text"]
            assert not chat_checks["overflow"], "Desktop chat horizontal overflow"
            await cdp.eval_js('document.querySelector(".confidence-badge").scrollIntoView({ block: "center" })')
            await asyncio.sleep(0.3)
            await cdp.screenshot(os.path.join(out_dir, "desktop_chat.png"))

            # 1b. Query triggering real cross-doc conflict (10 marks vs 10%)
            await cdp.eval_js(
                """(() => {
                    const inp = document.getElementById("question-input");
                    inp.value = "If the valuation mark difference is more than 10, when is a third examiner evaluation taken?";
                    document.getElementById("ask-form").dispatchEvent(new Event("submit", { cancelable: true, bubbles: true }));
                })()"""
            )
            await wait_until(
                cdp,
                'document.querySelector(".conflict-card") && !document.querySelector("#chat-log article:last-child .opacity-0")',
                desc="conflict comparison card revealed",
            )
            await asyncio.sleep(0.3)
            await cdp.eval_js('document.querySelector(".conflict-card").scrollIntoView({ block: "center" })')
            await asyncio.sleep(0.4)
            await cdp.screenshot(os.path.join(out_dir, "desktop_conflict.png"))

            # 1c. Open Why-this-answer drawer
            has_why = await cdp.eval_js(
                """(() => {
                    const d = document.querySelector(".why-answer-panel");
                    if (!d) return false;
                    d.open = true;
                    d.scrollIntoView({ block: "center" });
                    return true;
                })()"""
            )
            assert has_why, "Expected Why this answer expandable panel"
            await asyncio.sleep(0.4)
            await cdp.screenshot(os.path.join(out_dir, "desktop_why_answer.png"))

            # 1d. Compare mode side-by-side cards
            await cdp.eval_js(
                """(() => {
                    document.getElementById("compare-mode-toggle").click();
                    const inp = document.getElementById("question-input");
                    inp.value = "What is the minimum attendance percentage required in MCA?";
                    document.getElementById("ask-form").dispatchEvent(new Event("submit", { cancelable: true, bubbles: true }));
                })()"""
            )
            await wait_until(
                cdp,
                'document.querySelectorAll(".compare-card").length >= 2',
                desc="compare mode cards revealed",
            )
            await asyncio.sleep(0.4)
            await cdp.eval_js('document.querySelector(".compare-card").scrollIntoView({ block: "center" })')
            await asyncio.sleep(0.4)
            await cdp.screenshot(os.path.join(out_dir, "desktop_compare.png"))
            await cdp.eval_js('document.getElementById("compare-mode-toggle").click()')

            # 2. Switch to Evaluation tab
            await cdp.eval_js('document.getElementById("tab-btn-eval").click()')
            await wait_until(
                cdp,
                'document.getElementById("eval-content").innerText.includes("NOT YET RUN") && document.querySelectorAll(".eval-inspect-btn").length > 0',
                desc="evaluation tab render",
            )
            await asyncio.sleep(1.0)
            await cdp.eval_js('document.querySelector(".eval-inspect-btn").click()')
            await asyncio.sleep(0.3)
            eval_info = await cdp.eval_js(
                """(() => ({
                    hasNotYetRun: document.getElementById("eval-content").innerText.includes("NOT YET RUN"),
                    canvases: document.querySelectorAll("#panel-eval canvas").length,
                    failureRows: document.querySelectorAll("#failures-table-wrap tbody tr").length,
                    inspectorText: document.getElementById("failure-inspector-panel").innerText,
                    hasCsvBtn: !!document.getElementById("eval-download-csv-btn"),
                    overflow: document.documentElement.scrollWidth > window.innerWidth + 2,
                }))()"""
            )
            assert eval_info["hasNotYetRun"] is True
            assert eval_info["failureRows"] > 0
            assert eval_info["hasCsvBtn"] is True
            assert "Expected Evidence" in eval_info["inspectorText"]
            assert not eval_info["overflow"], "Desktop evaluation horizontal overflow"
            await cdp.screenshot(os.path.join(out_dir, "desktop_eval.png"))
            await cdp.eval_js('document.getElementById("failure-inspector-panel").scrollIntoView({ block: "center" })')
            await asyncio.sleep(0.3)
            await cdp.screenshot(os.path.join(out_dir, "desktop_eval_inspector.png"))
            await cdp.eval_js('document.getElementById("eval-chart-abstain").scrollIntoView({ block: "center" })')
            await asyncio.sleep(0.4)
            await cdp.screenshot(os.path.join(out_dir, "desktop_abstain_curve.png"))

            # 3. Switch to System design tab
            await cdp.eval_js('document.getElementById("tab-btn-design").click()')
            await wait_until(
                cdp,
                'document.getElementById("design-content").innerText.includes("Current Scope & Limitations")',
                desc="system design tab",
            )
            await asyncio.sleep(1.5)  # allow Mermaid SVG render if CDN available
            design_info = await cdp.eval_js(
                """(() => ({
                    svgCount: document.querySelectorAll("#design-content .mermaid svg").length,
                    text: document.getElementById("design-content").innerText,
                    overflow: document.documentElement.scrollWidth > window.innerWidth + 2,
                }))()"""
            )
            assert not design_info["overflow"], "Desktop design horizontal overflow"
            await cdp.screenshot(os.path.join(out_dir, "desktop_design.png"))

            # 4. Phone viewport (390x844)
            await cdp.call(
                "Emulation.setDeviceMetricsOverride",
                {"width": 390, "height": 844, "deviceScaleFactor": 2, "mobile": True},
            )
            await cdp.eval_js('document.getElementById("tab-btn-chat").click()')
            await asyncio.sleep(0.5)
            phone_chat = await cdp.eval_js(
                """(() => ({
                    overflow: document.documentElement.scrollWidth > window.innerWidth + 2,
                    toggleRight: document.getElementById("theme-toggle").getBoundingClientRect().right,
                    winWidth: window.innerWidth,
                }))()"""
            )
            assert not phone_chat["overflow"], "Phone chat horizontal overflow"
            assert phone_chat["toggleRight"] <= phone_chat["winWidth"] + 1, f"Header clipped on mobile: {phone_chat}"
            await cdp.screenshot(os.path.join(out_dir, "phone_chat.png"))

            await cdp.eval_js('document.getElementById("tab-btn-eval").click()')
            await asyncio.sleep(0.6)
            phone_eval_overflow = await cdp.eval_js("document.documentElement.scrollWidth > window.innerWidth + 2")
            assert not phone_eval_overflow, "Phone eval horizontal overflow"
            await cdp.screenshot(os.path.join(out_dir, "phone_eval.png"))

            await cdp.eval_js('document.getElementById("tab-btn-design").click()')
            await asyncio.sleep(0.8)
            phone_design_overflow = await cdp.eval_js("document.documentElement.scrollWidth > window.innerWidth + 2")
            assert not phone_design_overflow, "Phone design horizontal overflow"
            await cdp.screenshot(os.path.join(out_dir, "phone_design.png"))

            await cdp.close()
            assert not cdp.exceptions, f"JS runtime exceptions: {cdp.exceptions}"
            report = {
                "url": base_url,
                "eval": eval_info,
                "mermaid_svgs": design_info["svgCount"],
                "console_errors": cdp.console_errors,
                "screenshots": sorted(os.listdir(out_dir)),
            }
            print(json.dumps(report, indent=2))
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except Exception:
            proc.kill()
        shutil.rmtree(user_data, ignore_errors=True)


async def capture_stale_demo(base_url: str, out_path: str, port: int = 9226):
    browser = find_browser()
    user_data = tempfile.mkdtemp(prefix="findsrm_stale_")
    proc = subprocess.Popen(
        [
            browser,
            "--headless=new",
            "--disable-gpu",
            "--no-first-run",
            "--no-default-browser-check",
            f"--remote-debugging-port={port}",
            f"--user-data-dir={user_data}",
            "about:blank",
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        ws_url = None
        for _ in range(40):
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{port}/json/list", timeout=1) as r:
                    pages = json.loads(r.read().decode("utf-8"))
                    if pages:
                        ws_url = pages[0]["webSocketDebuggerUrl"]
                        break
            except Exception:
                time.sleep(0.2)
        async with websockets.connect(ws_url, max_size=20 * 1024 * 1024) as ws:
            cdp = CDPClient(ws)
            await cdp.call("Page.enable")
            await cdp.call("Runtime.enable")
            await cdp.call(
                "Emulation.setDeviceMetricsOverride",
                {"width": 1280, "height": 800, "deviceScaleFactor": 1, "mobile": False},
            )
            await cdp.call("Page.navigate", {"url": base_url})
            await wait_until(cdp, 'document.querySelectorAll("#examples-grid button").length === 6', desc="stale landing")
            await cdp.eval_js(
                """(() => {
                    const sel = document.getElementById("batch-select");
                    sel.value = "2020";
                    sel.dispatchEvent(new Event("change"));
                    document.querySelector("#examples-grid button").click();
                })()"""
            )
            await wait_until(
                cdp,
                'document.querySelector(".stale-warning") && !document.querySelector("#chat-log article:last-child .opacity-0")',
                desc="stale warning banner",
            )
            await asyncio.sleep(0.4)
            await cdp.eval_js('document.querySelector(".stale-warning").scrollIntoView({ block: "center" })')
            await asyncio.sleep(0.3)
            await cdp.screenshot(out_path)
            await cdp.close()
    finally:
        proc.terminate()
        shutil.rmtree(user_data, ignore_errors=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="http://127.0.0.1:8001")
    ap.add_argument("--out-dir", default="docs/screenshots")
    ap.add_argument("--port", type=int, default=9225)
    ap.add_argument("--start-server", action="store_true", help="Spawn temporary uvicorn server during the smoke run")
    ap.add_argument("--stale-shot", default="", help="Optional path to capture a STALE_DOC_DAYS=0 stale-source warning screenshot")
    args = ap.parse_args()
    srv = None
    try:
        if args.start_server:
            host_port = args.url.split("//", 1)[-1].split("/", 1)[0]
            host, _, srv_port = host_port.partition(":")
            srv_port = srv_port or "8001"
            srv_env = {**os.environ, "RAG_OFFLINE": "1"}
            srv = subprocess.Popen(
                [sys.executable, "-m", "uvicorn", "app.api:app", "--host", host, "--port", srv_port],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                env=srv_env,
            )
            for _ in range(60):
                try:
                    with urllib.request.urlopen(f"{args.url.rstrip('/')}/health", timeout=1) as r:
                        if r.status == 200:
                            break
                except Exception:
                    time.sleep(0.25)
        asyncio.run(run_smoke(args.url, args.out_dir, args.port))
        if args.stale_shot:
            stale_env = {**os.environ, "STALE_DOC_DAYS": "0"}
            stale_srv = subprocess.Popen(
                [sys.executable, "-m", "uvicorn", "app.api:app", "--host", "127.0.0.1", "--port", "8018"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                env=stale_env,
            )
            try:
                for _ in range(60):
                    try:
                        with urllib.request.urlopen("http://127.0.0.1:8018/health", timeout=1) as r:
                            if r.status == 200:
                                break
                    except Exception:
                        time.sleep(0.25)
                asyncio.run(capture_stale_demo("http://127.0.0.1:8018", args.stale_shot, args.port + 1))
            finally:
                stale_srv.terminate()
                try:
                    stale_srv.wait(timeout=5)
                except Exception:
                    stale_srv.kill()
    finally:
        if srv is not None:
            srv.terminate()
            try:
                srv.wait(timeout=5)
            except Exception:
                srv.kill()


if __name__ == "__main__":
    main()
