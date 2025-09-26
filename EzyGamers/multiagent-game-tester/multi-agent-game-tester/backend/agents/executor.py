from __future__ import annotations
import asyncio
import os
import random
from datetime import datetime
from typing import Dict, Any, List

from backend.models import ExecutionResult, ExecutionStepResult, ExecutionArtifact, TestCase
from backend.utils import ensure_dir, safe_filename
from backend.agents.artifacts import save_text, save_json, save_binary

ARTIFACT_ROOT = "backend/data/artifacts"


def _playwright_available() -> bool:
    try:
        import playwright  # noqa
        return True
    except Exception:
        return False


async def _exec_playwright(test: TestCase, agent_id: str) -> ExecutionResult:
    from playwright.async_api import async_playwright

    started = datetime.utcnow()
    steps_results: List[ExecutionStepResult] = []
    test_dir = ensure_dir(os.path.join(ARTIFACT_ROOT, test.id, agent_id))

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context()
        page = await context.new_page()

        network_events: List[Dict[str, Any]] = []
        console_log_path = os.path.join(test_dir, "console.log")

        page.on("console", lambda msg: save_text(console_log_path, msg.text()))
        page.on("response", lambda resp: network_events.append({"url": resp.url, "status": resp.status}))

        try:
            for idx, step in enumerate(test.steps):
                status = "ok"
                message = None
                artifacts = ExecutionArtifact()

                try:
                    action = step.get("action")

                    if action == "navigate":
                        await page.goto(step["target"])

                    elif action == "wait_for_selector":
                        await page.wait_for_selector(step["selector"], timeout=5000)

                    elif action == "click":
                        sel = step["selector"]
                        optional = step.get("optional", False)
                        try:
                            await page.click(sel)
                        except Exception as ex:
                            if not optional:
                                raise
                            message = f"Optional click skipped: {ex}"

                    elif action == "input":
                        sel = step["selector"]
                        val = step.get("value", "")
                        optional = step.get("optional", False)
                        try:
                            await page.fill(sel, str(val))
                        except Exception as ex:
                            if not optional:
                                raise
                            message = f"Optional input skipped: {ex}"

                    elif action in ("submit", "press_enter"):
                        sel = step.get("selector")
                        if sel:
                            try:
                                await page.click(sel)
                            except Exception:
                                await page.keyboard.press("Enter")
                        else:
                            await page.keyboard.press("Enter")

                    elif action == "assert_text":
                        sel = step["selector"]
                        expected = step["expected"]
                        content = await page.text_content(sel)
                        assert content and expected.lower() in content.lower(), \
                            f"Expected '{expected}' in '{content}'"

                    elif action == "assert_contains_any":
                        sel = step["selector"]
                        expected_any = step.get("expected_any", [])
                        content = await page.text_content(sel)
                        assert content and any(e.lower() in content.lower() for e in expected_any), \
                            f"None of {expected_any} in '{content}'"

                    else:
                        message = f"Unknown action: {action}"

                    # --- Save artifacts ---
                    screenshot = await page.screenshot(full_page=True)
                    screenshot_path = os.path.join(test_dir, f"step-{idx+1}.png")
                    save_binary(screenshot_path, screenshot)
                    artifacts.screenshot_path = screenshot_path

                    dom_html = await page.content()
                    dom_path = os.path.join(test_dir, f"step-{idx+1}.html")
                    save_text(dom_path, dom_html)
                    artifacts.dom_path = dom_path

                    net_path = os.path.join(test_dir, f"network.json")
                    save_json(net_path, {"events": network_events})
                    artifacts.network_path = net_path

                    artifacts.console_path = console_log_path

                except AssertionError as ae:
                    status = "error"
                    message = str(ae)
                except Exception as ex:
                    status = "error"
                    message = str(ex)

                steps_results.append(ExecutionStepResult(
                    step_index=idx,
                    status=status,
                    message=message,
                    artifacts=artifacts
                ))

        finally:
            await browser.close()

    ended = datetime.utcnow()
    final_status = "pass" if all(s.status == "ok" for s in steps_results) else "fail"

    return ExecutionResult(
        test_id=test.id,
        agent_id=agent_id,
        status=final_status,
        steps=steps_results,
        started_at=started,
        ended_at=ended
    )


async def _exec_simulator(test: TestCase, agent_id: str, random_fail: bool = True) -> ExecutionResult:
    started = datetime.utcnow()
    steps_results: List[ExecutionStepResult] = []
    test_dir = ensure_dir(os.path.join(ARTIFACT_ROOT, test.id, agent_id))

    for idx, step in enumerate(test.steps):
        status = "ok"
        message = None
        artifacts = ExecutionArtifact()

        try:
            action = step.get("action")

            if random_fail and action.startswith("assert") and random.random() < 0.1:
                raise AssertionError("Simulator assertion failed (randomized)")

            screenshot_path = os.path.join(test_dir, f"step-{idx+1}.png")
            save_binary(screenshot_path, b"\x89PNG\r\n")  # dummy PNG header
            artifacts.screenshot_path = screenshot_path

            dom_path = os.path.join(test_dir, f"step-{idx+1}.html")
            save_text(dom_path, f"<html><body>Simulator DOM for {test.title} step {idx+1}</body></html>")
            artifacts.dom_path = dom_path

            console_path = os.path.join(test_dir, "console.log")
            save_text(console_path, f"[sim] Executed {action}")
            artifacts.console_path = console_path

            net_path = os.path.join(test_dir, "network.json")
            save_json(net_path, {"events": [{"url": "sim://event", "status": 200}]})
            artifacts.network_path = net_path

        except AssertionError as ae:
            status = "error"
            message = str(ae)
        except Exception as ex:
            status = "error"
            message = str(ex)

        steps_results.append(ExecutionStepResult(
            step_index=idx,
            status=status,
            message=message,
            artifacts=artifacts
        ))

    ended = datetime.utcnow()
    final_status = "pass" if all(s.status == "ok" for s in steps_results) else "fail"

    return ExecutionResult(
        test_id=test.id,
        agent_id=agent_id,
        status=final_status,
        steps=steps_results,
        started_at=started,
        ended_at=ended
    )


class ExecutorAgent:
    def __init__(self, agent_id: str, use_random_fail: bool = True):
        self.agent_id = agent_id
        self._real = _playwright_available()
        self._random_fail = use_random_fail

    async def run(self, test: TestCase) -> ExecutionResult:
        if self._real:
            return await _exec_playwright(test, self.agent_id)
        return await _exec_simulator(test, self.agent_id, random_fail=self._random_fail)
