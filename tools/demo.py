# SPDX-License-Identifier: AGPL-3.0-or-later. Copyright (C) 2026 Mateo Bauvir, see NOTICE.
"""Film docs/demonstration.webp, the visit of the website that opens the README.

Chrome plays the visit below on the pages of dist/, with a clock that only moves when we tell it
to. Each picture is taken while time stands still, so the film is smooth on any computer.

To change the film, change `tour`, then:

    python -m entredeux --offline
    python tools/demo.py
"""

from __future__ import annotations

import io
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from PIL import Image
from playwright.sync_api import Page, sync_playwright

ROOT = Path(__file__).resolve().parent.parent
FILM = ROOT / "docs" / "demonstration.webp"
STILL = ROOT / "docs" / "demonstration-fixe.webp"  # for those who turned animations off

WINDOW = {"width": 1200, "height": 720}
SHARPNESS = 1.25  # pixels of the film for each pixel of the window
RATE = 20  # pictures per second
QUALITY = 82  # up to 100, for a heavier file


def tour(film: Film) -> None:
    film.wait(0.6)
    film.click("#query")
    film.type("libra")
    film.wait(0.3)
    film.click("#found li button")
    film.wait(3)
    film.click("#tabs button[value=saison]")
    film.wait(1.6)
    film.click("#ranking .more")
    film.wait(2)
    film.click(".brand")
    film.wait(2.5)


class Film:
    def __init__(self, page: Page) -> None:
        self._page = page
        self._mouse = (820, 640)
        self.pictures: list[bytes] = []
        self.durations: list[int] = []  # in milliseconds
        page.mouse.move(*self._mouse)

    def wait(self, seconds: float) -> None:
        for _ in range(round(seconds * RATE)):
            self._shoot()

    def type(self, text: str) -> None:
        for letter in text:
            self._page.keyboard.type(letter)
            self.wait(0.15)

    def click(self, selector: str) -> None:
        """Take the mouse there first, starting and stopping gently."""
        box = self._page.locator(selector).first.bounding_box()
        assert box, f"{selector} is not on the page"
        (x, y), target = self._mouse, (box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
        steps = round(0.7 * RATE)
        for step in range(1, steps + 1):
            done = step / steps
            done *= done * (3 - 2 * done)
            self._page.mouse.move(x + (target[0] - x) * done, y + (target[1] - y) * done)
            self._shoot()
        self._mouse = target
        self.wait(0.15)
        self._page.mouse.click(*target)
        self._page.wait_for_timeout(400)  # of real time, to load what comes next

    def _shoot(self) -> None:
        self._page.evaluate("step => window.advance(step)", 1000 / RATE)
        picture = self._page.screenshot(type="png")
        if self.pictures and picture == self.pictures[-1]:
            self.durations[-1] += 1000 // RATE
        else:
            self.pictures.append(picture)
            self.durations.append(1000 // RATE)


# Takes the place of the clock of the browser: timers, animations written in JavaScript, and those
# of the style sheet all wait for `advance`.
CLOCK = """(() => {
  const realTimeout = window.setTimeout;
  const breathe = () => new Promise((done) => realTimeout(done, 0));
  const jobs = new Map();
  const births = new Map(); // of the animations
  let now = 1000;
  let last = 0;

  performance.now = () => now;
  window.setTimeout = (run, delay = 0, ...rest) => {
    jobs.set(++last, { at: now + delay, run: () => run(...rest) });
    return last;
  };
  window.requestAnimationFrame = (run) => {
    jobs.set(++last, { at: now, frame: true, run: () => run(now) });
    return last;
  };
  window.clearTimeout = window.cancelAnimationFrame = (id) => jobs.delete(id);

  window.advance = async (duration) => {
    const before = now;
    now += duration;
    // A timer can start another one that is due as well. Frames only run once.
    for (let round = 0; round < 6; round++) {
      const due = [...jobs].filter(([, { at, frame }]) => at <= now && !(frame && round));
      for (const [id, { run }] of due) if (jobs.delete(id)) run();
      await breathe();
    }
    for (const animation of document.getAnimations()) {
      if (!births.has(animation)) {
        births.set(animation, before);
        animation.pause();
      }
      const age = now - births.get(animation);
      if (age < animation.effect.getComputedTiming().endTime) animation.currentTime = age;
      else animation.finish();
    }
    await breathe();
  };
})()"""


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *_: object) -> None:
        pass


def main() -> None:
    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(Quiet, directory=ROOT / "dist"))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    with sync_playwright() as playwright:
        # The option is for computers without a graphics card: it lets Chrome draw the water.
        browser = playwright.chromium.launch(channel="chrome", args=["--enable-unsafe-swiftshader"])
        page = browser.new_page(viewport=WINDOW, device_scale_factor=SHARPNESS)
        page.add_init_script(CLOCK)
        page.goto(f"http://127.0.0.1:{server.server_port}/")
        page.wait_for_timeout(700)
        page.evaluate("window.advance(4000)")  # past the arrival of the page
        film = Film(page)
        tour(film)
        browser.close()

    first, *others = [Image.open(io.BytesIO(picture)).convert("RGB") for picture in film.pictures]
    first.save(
        FILM,
        save_all=True,
        append_images=others,
        duration=film.durations,
        loop=0,
        quality=QUALITY,
        method=4,
        minimize_size=True,
    )
    others[-1].save(STILL, quality=QUALITY)
    seconds, size = sum(film.durations) / 1000, FILM.stat().st_size / 1e6
    print(f"{FILM.relative_to(ROOT)}: {seconds:.1f} s, {size:.1f} MB")


if __name__ == "__main__":
    main()
