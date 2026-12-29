#!/usr/bin/env python3
"""Crawl a website and report its broken links."""

import argparse
import sys
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
from http.client import HTTPException
from urllib.error import HTTPError
from urllib.parse import quote, urldefrag, urljoin, urlsplit
from urllib.request import Request, urlopen

HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; link-checker)"}
LINK_ATTRIBUTES = {"a": "href", "link": "href", "img": "src", "script": "src", "iframe": "src"}

# Sites often answer bots with these codes even though the page works in a browser.
UNCERTAIN_STATUSES = {401, 403, 429, 999}


class LinkParser(HTMLParser):
    """Collect the address of every link, image, script and frame on a page."""

    def __init__(self):
        super().__init__()
        self.links = []

    def handle_starttag(self, tag, attrs):
        address = dict(attrs).get(LINK_ATTRIBUTES.get(tag))
        if address:
            self.links.append(address)


def extract_links(html, page_url):
    """Return the absolute http(s) links on a page, without #fragments."""
    parser = LinkParser()
    parser.feed(html)
    links = set()
    for address in parser.links:
        try:
            url = urldefrag(urljoin(page_url, address.strip())).url
        except ValueError:
            continue  # Not a valid address, such as "http://[".
        if url.startswith(("http://", "https://")):
            links.add(quote(url, safe="%/:=&?~+!$,;'@()*[]"))
    return links


def fetch(url, site, timeout):
    """Return (status or error text, final URL, HTML).

    The HTML is only downloaded for pages on `site`. A `site` of None accepts any host.
    """
    try:
        with urlopen(Request(url, headers=HEADERS), timeout=timeout) as response:
            final_url = response.url
            is_ours = site is None or urlsplit(final_url).netloc == site
            html = ""
            if is_ours and response.headers.get_content_type() == "text/html":
                charset = response.headers.get_content_charset() or "utf-8"
                html = response.read().decode(charset, errors="replace")
            return response.status, final_url, html
    except HTTPError as error:
        return error.code, url, ""
    except (OSError, HTTPException, ValueError, LookupError) as error:
        return str(getattr(error, "reason", error)) or type(error).__name__, url, ""


def crawl(start_url, max_links, timeout, workers):
    """Check links outwards from start_url.

    Return (results, found_on): the status of each URL, and the page that linked to it.
    """
    results = {}
    found_on = {start_url: "start"}
    queue = [start_url]
    site = None

    with ThreadPoolExecutor(workers) as pool:
        while queue:
            answers = list(pool.map(lambda url: fetch(url, site, timeout), queue))
            next_queue = []
            for url, (status, final_url, html) in zip(queue, answers):
                results[url] = status
                # The first page decides the host, in case it redirects to www.
                site = site or urlsplit(final_url).netloc
                for link in sorted(extract_links(html, final_url)):
                    if link not in found_on and len(found_on) < max_links:
                        found_on[link] = url
                        next_queue.append(link)
            queue = next_queue

    return results, found_on


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url", help="page to start from, such as https://example.com")
    parser.add_argument("--max-links", type=int, default=500, help="stop after this many links (default 500)")
    parser.add_argument("--timeout", type=float, default=10, help="seconds to wait for each link (default 10)")
    parser.add_argument("--workers", type=int, default=8, help="links to check at once (default 8)")
    options = parser.parse_args()

    if not options.url.startswith(("http://", "https://")):
        parser.error("the URL must start with http:// or https://")
    if options.workers < 1:
        parser.error("--workers must be at least 1")

    results, found_on = crawl(options.url, options.max_links, options.timeout, options.workers)

    broken = 0
    for url, status in results.items():
        if status in UNCERTAIN_STATUSES:
            label = "CHECK BY HAND"
        elif isinstance(status, str) or status >= 400:
            label = "BROKEN"
            broken += 1
        else:
            continue
        print(f"{label} [{status}] {url}\n    found on: {found_on[url]}")

    print(f"{len(results)} links checked, {broken} broken")
    if len(found_on) >= options.max_links:
        print("Reached the link limit. Raise --max-links to check more.")
    return 1 if broken else 0


if __name__ == "__main__":
    sys.exit(main())
