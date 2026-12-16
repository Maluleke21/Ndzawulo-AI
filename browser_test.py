"""Run against an isolated database on an ephemeral port."""

import os
import socket
import tempfile
import threading
import time

import uvicorn
from playwright.sync_api import expect, sync_playwright

from app import app

with (
    tempfile.TemporaryDirectory() as tmp,
    socket.socket() as sock,
    sync_playwright() as p,
):
    sock.bind(("127.0.0.1", 0))
    server = uvicorn.Server(uvicorn.Config(app, log_level="error"))
    thread = threading.Thread(
        target=server.run, kwargs={"sockets": [sock]}, daemon=True
    )
    thread.start()
    for _ in range(100):
        if server.started:
            break
        time.sleep(0.05)
    b = p.chromium.launch(executable_path=os.getenv("CHROME_BIN"))
    for w in [390, 1280]:
        os.environ["ND_DB"] = tmp + "/" + str(w) + ".sqlite3"
        t = b.new_page(viewport={"width": w, "height": 850})
        t.set_default_timeout(4000)
        errors = []
        t.on("pageerror", lambda e: errors.append(str(e)))
        t.goto("http://127.0.0.1:" + str(sock.getsockname()[1]))
        for i in range(3):
            t.select_option("#sample", str(i))
            t.click("#run")
            expect(t.locator("article")).to_have_count(2 * (i + 1))
        t.click("#run")
        expect(t.locator("#notice")).to_contain_text("Enter notes")
        t.locator("article input").first.click()
        expect(t.locator("article")).to_have_count(5)
        t.reload()
        t.click('#filters button:text-is("Done")')
        expect(t.locator("article")).to_have_count(1)
        t.click("article button")
        t.fill("#owner", "Denzo")
        t.click("#editor button:last-child")
        expect(t.locator("#list")).to_contain_text("Denzo")
        t.click("#add")
        t.fill("#title", "Read <b>text</b>")
        t.click("#editor button:last-child")
        expect(t.locator("#list")).to_contain_text("<b>text</b>")
        t.fill("#search", "Read")
        expect(t.locator("article")).to_have_count(1)
        t.on("dialog", lambda d: d.accept())
        t.click('article button:text-is("Remove")')
        expect(t.locator("article")).to_have_count(0)
        assert t.evaluate("document.documentElement.scrollWidth") <= w
        assert not errors, errors
        print(w, "passed")
        t.close()
    b.close()
    server.should_exit = True
    thread.join(3)
