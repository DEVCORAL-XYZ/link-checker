# link-checker

Crawls a website and lists its broken links, images and scripts, with the page each one was found on.

Needs Python 3.9 or newer. No packages to install.

```sh
python3 link_checker.py https://example.com
```

```
BROKEN [404] https://example.com/old-page
    found on: https://example.com/about
42 links checked, 1 broken
```

| Option | Default | Meaning |
| --- | --- | --- |
| `--max-links` | 500 | Stop after this many links |
| `--timeout` | 10 | Seconds to wait for each link |
| `--workers` | 8 | Links to check at once |

Links to other sites are checked but not crawled. `CHECK BY HAND` means the site refused an automated request, so the link may still work in a browser.

The exit code is 1 when a link is broken, so it can be used in CI. It does not run JavaScript, so links added by scripts are not seen.

Run the tests with `python3 test_link_checker.py`.
