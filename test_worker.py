import json, subprocess, unittest
from types import SimpleNamespace
import worker


def done(result, code=0, is_error=False, stderr=""):
    return SimpleNamespace(returncode=code, stdout=json.dumps({"result": result, "is_error": is_error}), stderr=stderr)


class AskTests(unittest.TestCase):
    def test_reply_and_add(self):
        run = lambda *a, **k: done('```json\n{"reply": "Qo\'shildi", "add": {"type": "income", "amount": "2 000 000", "date": "2026-12-14"}}\n```')
        reply, add = worker.ask_claude("q", {}, run=run, claude="/x/claude")
        self.assertEqual(reply, "Qo'shildi")
        self.assertEqual(add, {"type": "income", "amount": 2000000, "date": "2026-12-14"})

    def test_bad_add_dropped_and_errors(self):
        run = lambda *a, **k: done('{"reply": "ok", "add": {"type": "x", "amount": 5}}')
        self.assertEqual(worker.ask_claude("q", {}, run=run, claude="c"), ("ok", None))
        with self.assertRaisesRegex(RuntimeError, "not logged in"):
            worker.ask_claude("q", {}, run=lambda *a, **k: done("Invalid API key · Please run /login", 1, True), claude="c")
        def slow(*a, **k): raise subprocess.TimeoutExpired("c", 1)
        with self.assertRaisesRegex(RuntimeError, "vaqt"):
            worker.ask_claude("q", {}, run=slow, claude="c")

    def test_command_has_no_tools(self):
        seen = {}
        def run(cmd, **k):
            seen["cmd"] = cmd
            return done('{"reply": "a", "add": null}')
        worker.ask_claude("savol", {"today": "2026-12-21"}, run=run, claude="c")
        self.assertIn("--tools", seen["cmd"]); self.assertEqual(seen["cmd"][seen["cmd"].index("--tools") + 1], "")
        self.assertIn("savol", seen["cmd"][2]); self.assertIn("2026-12-21", seen["cmd"][2])


class StepTests(unittest.TestCase):
    def test_no_job(self):
        calls = []
        self.assertFalse(worker.step("s", call=lambda n, p: calls.append(n), send=lambda: calls.append("send")))
        self.assertEqual(calls, ["hisob_dev_voice_take"])

    def test_done_and_fail(self):
        calls = []
        def call(name, payload):
            calls.append((name, payload))
            return {"job_id": "j1", "kind": "ask", "question": "q", "context": {}} if name == "hisob_dev_voice_take" else None
        self.assertTrue(worker.step("s", call=call, ask=lambda q, c: ("javob", None), send=lambda: calls.append(("send", None))))
        self.assertEqual(calls[1], ("hisob_dev_ask_done", {"p_secret": "s", "p_job_id": "j1", "p_reply": "javob", "p_add": None}))
        self.assertEqual(calls[0][1]["p_kinds"], ["ask", "ask2"]); self.assertEqual(calls[-1][0], "send")
        calls.clear()
        def boom(q, c): raise RuntimeError("claude: xatolik")
        worker.step("s", call=call, ask=boom, send=lambda: None)
        self.assertEqual(calls[1][0], "hisob_dev_voice_fail")


class V2Tests(unittest.TestCase):
    def test_prompt_job_uses_apply(self):
        calls = []
        def call(name, payload):
            calls.append((name, payload))
            return {"job_id": "j2", "kind": "ask", "prompt": "P"} if name == "hisob_dev_voice_take" else None
        seen = {}
        def ask2(p, image=None):
            seen["p"] = p; seen["img"] = image
            return {"reply": "ok", "actions": [{"op": "delete_entry", "id": "x"}]}
        worker.step("s", call=call, ask2=ask2, send=lambda: None)
        self.assertEqual(seen["p"], "P"); self.assertIsNone(seen["img"])
        self.assertEqual(calls[1], ("hisob_dev_ask_apply", {"p_secret": "s", "p_job_id": "j2",
                                    "p_result": {"reply": "ok", "actions": [{"op": "delete_entry", "id": "x"}]}}))

    def test_ask_v2_filters_actions(self):
        run = lambda *a, **k: done('{"reply": " Bajardim ", "actions": [{"op": "add"}, "bad", 5]}')
        self.assertEqual(worker.ask_v2("P", run=run, claude="c"), {"reply": "Bajardim", "actions": [{"op": "add"}]})


class PhotoTests(unittest.TestCase):
    def test_image_job_written_and_read_tool_only(self):
        seen = {}
        def run(cmd, cwd=None, **k):
            seen["cmd"] = cmd
            path = cmd[2].split("RASM: ")[1].strip()
            seen["ok"] = path.startswith(cwd) and path.endswith(".png") and open(path, "rb").read() == b"\x89PNGxx"
            return done('{"reply": "Qo\'shdim", "actions": [{"op": "add", "type": "expense", "amount": 5}]}')
        out = worker.ask_v2("P", run=run, claude="c", image=b"\x89PNGxx")
        self.assertTrue(seen["ok"]); self.assertEqual(out["actions"][0]["amount"], 5)
        self.assertEqual(seen["cmd"][seen["cmd"].index("--tools") + 1], "Read")
        self.assertEqual(seen["cmd"][seen["cmd"].index("--allowedTools") + 1], "Read")

    def test_step_decodes_image(self):
        seen = {}
        def call(name, payload):
            return {"job_id": "j3", "kind": "ask", "prompt": "P", "image_b64": "/9j/4A=="} if name == "hisob_dev_voice_take" else None
        def ask2(p, image=None):
            seen["img"] = image
            return {"reply": "ok", "actions": []}
        worker.step("s", call=call, ask2=ask2, send=lambda: None)
        self.assertEqual(seen["img"], b"\xff\xd8\xff\xe0")


class RegisterTests(unittest.TestCase):
    def test_claims_once_then_sets_url(self):
        calls = []
        def call(name, payload):
            calls.append(name)
            if name == "hisob_dev_voice_take":
                raise worker.RpcError("UNAUTHORIZED", 400)
        worker.register("s" * 40, call=call, env={"HISOB_LINK_CODE": "ABCD2345", "RENDER_EXTERNAL_URL": "https://x.onrender.com/"})
        self.assertEqual(calls, ["hisob_dev_voice_take", "hisob_dev_claim_own", "hisob_dev_wake_url"])

    def test_already_linked_no_claim(self):
        calls = []
        worker.register("s", call=lambda n, p: calls.append(n), env={"HISOB_LINK_CODE": "OLD"})
        self.assertEqual(calls, ["hisob_dev_voice_take"])


if __name__ == "__main__":
    unittest.main()
