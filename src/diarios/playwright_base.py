"""Base para spiders que exigem renderização de JavaScript (Playwright).

Uso típico dentro de `check`:

    with self.page() as page:
        page.goto(self.url, wait_until="networkidle")
        page.wait_for_selector("...")
        html = page.content()
        # parsear html com bs4 ou usar page.query_selector_all(...)
"""
from __future__ import annotations

import contextlib
from typing import ClassVar, Iterator

from playwright.sync_api import Page, sync_playwright

from .base import BaseSpider, DEFAULT_HEADERS


class PlaywrightSpider(BaseSpider):
    engine: ClassVar[str] = "playwright"

    # Alguns portais são lentos; timeout de navegação em ms.
    nav_timeout: int = 45_000

    @contextlib.contextmanager
    def page(self, **context_kwargs) -> Iterator[Page]:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context(
                user_agent=DEFAULT_HEADERS["User-Agent"],
                locale="pt-BR",
                ignore_https_errors=True,
                **context_kwargs,
            )
            page = context.new_page()
            page.set_default_timeout(self.nav_timeout)
            try:
                yield page
            finally:
                context.close()
                browser.close()
