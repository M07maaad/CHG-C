from playwright.sync_api import sync_playwright
import json, time, sys

URL = "http://127.0.0.1:8123/"
out = {}

JS_PRO = """() => {
  const cam = document.getElementById('camVideo');
  const scr = document.getElementById('scrVideo');
  const g = s => (s && s.srcObject) ? s.srcObject.getVideoTracks().map(t => t.label) : [];
  return {
    cam: g(cam),
    scr: g(scr),
    conn: document.getElementById('txtConn').textContent,
    name: document.getElementById('pillName').textContent,
    summary: document.getElementById('ansSummary').textContent,
    rows: Array.from(document.querySelectorAll('#ansList li')).map(li => li.textContent),
    logs: Array.from(document.querySelectorAll('#log li')).map(li => li.textContent).slice(0, 6)
  };
}"""

JS_STU = """() => ({
  proctor: document.getElementById('txtProctor').textContent,
  cam: document.getElementById('txtCam').textContent,
  scr: document.getElementById('txtScr').textContent,
  timer: document.getElementById('timerPill').textContent,
  bannerHidden: document.getElementById('banner').hidden,
  bannerText: document.getElementById('banner').textContent,
  logs: Array.from(document.querySelectorAll('#log li')).map(li => li.textContent).slice(0, 6)
})"""

with sync_playwright() as p:
    b = p.chromium.launch(
        executable_path="/usr/bin/google-chrome",
        headless=True,
        args=[
            "--no-sandbox",
            "--use-fake-ui-for-media-stream",
            "--use-fake-device-for-media-stream",
            "--auto-select-desktop-capture-source=Entire screen",
            "--enable-usermedia-screen-capturing",
            "--allow-http-screen-capture",
            "--autoplay-policy=no-user-gesture-required",
        ],
    )
    ctx = b.new_context(permissions=["camera", "microphone"])
    errs = []

    stu = ctx.new_page()
    stu.on("pageerror", lambda e: errs.append("STU:" + str(e)))
    stu.on("console", lambda m: errs.append("STU-console:" + m.text) if m.type == "error" else None)
    stu.goto(URL + "exam.html")
    stu.fill("#name", "محمد حماد")
    stu.click("#start")
    try:
        stu.wait_for_selector("#exam:not([hidden])", timeout=20000)
        out["student_started"] = True
    except Exception:
        out["student_started"] = False
        out["student_err"] = stu.inner_text("#err") if stu.query_selector("#err") else ""
        out["errors"] = errs
        print(json.dumps(out, ensure_ascii=False, indent=1))
        sys.exit(0)

    code = stu.inner_text("#codeOut").strip()
    out["code"] = code
    time.sleep(3)

    pro = ctx.new_page()
    pro.on("pageerror", lambda e: errs.append("PRO:" + str(e)))
    pro.on("console", lambda m: errs.append("PRO-console:" + m.text) if m.type == "error" else None)
    pro.goto(URL + "proctor.html")
    pro.fill("#code", code)
    pro.click("#join")
    try:
        pro.wait_for_selector("#live:not([hidden])", timeout=20000)
        out["proctor_connected"] = True
    except Exception:
        out["proctor_connected"] = False
        out["proctor_status"] = pro.inner_text("#txtConn")

    time.sleep(6)
    stu.click('input[name="q0"][value="1"]')
    stu.click('input[name="q2"][value="3"]')
    time.sleep(3)

    out["proctor_state"] = pro.evaluate(JS_PRO)
    out["student_state"] = stu.evaluate(JS_STU)

    pro.fill("#nudge", "عدّل الكاميرا")
    pro.click("#sendNudge")
    time.sleep(2)
    out["student_after_nudge"] = stu.evaluate(JS_STU)

    pro.screenshot(path="/workspace/exam-proctor/shot-proctor.png", full_page=True)
    stu.screenshot(path="/workspace/exam-proctor/shot-exam.png", full_page=True)
    out["errors"] = errs[:10]
    b.close()

print(json.dumps(out, ensure_ascii=False, indent=1))
