"""Fetch the first chapter of a public Archive of Our Own work."""

import argparse

import httpx
from bs4 import BeautifulSoup


def fetch_first_chapter(work_id: int | str) -> str:
    """Return the first chapter's plain text for a positive AO3 work ID.

    Raises ValueError for an invalid ID or if the page has no readable first
    chapter. Network and HTTP status errors propagate from HTTPX.
    """
    work_id = str(work_id)
    if not work_id.isascii() or not work_id.isdecimal() or not work_id.lstrip("0"):
        raise ValueError("AO3 work ID must be a positive integer")

    work_url = f"https://archiveofourown.org/works/{work_id}"
    with httpx.Client(follow_redirects=True, timeout=15.0) as client:
        response = client.get(work_url)
        response.raise_for_status()
        page = BeautifulSoup(response.text, "html.parser")

        adult_warning = page.select_one(
            'p.caution.notice + ul.actions a[href*="view_adult=true"]'
        )
        if adult_warning is not None:
            response = client.get(work_url, params={"view_adult": "true"})
            response.raise_for_status()
            page = BeautifulSoup(response.text, "html.parser")

    story = page.select_one(
        '#chapters > #chapter-1 > .userstuff[role="article"], '
        "#chapters > .userstuff"
    )
    if story is not None:
        heading = story.select_one(":scope > #work.landmark")
        if heading is not None:
            heading.decompose()

        # Keep block boundaries without inserting spaces around inline markup.
        for block in story.select("p, div, li, blockquote, br, hr, h1, h2, h3, h4, h5, h6"):
            block.insert_after("\n")
        text = "\n".join(line.strip() for line in story.get_text().splitlines() if line.strip())
        if text:
            return text

    raise ValueError(f"No readable first chapter found for AO3 work {work_id}")


print(fetch_first_chapter(98891371))
# if __name__ == "__main__":
#     parser = argparse.ArgumentParser(description=__doc__)
#     parser.add_argument("work_id", help="The number after /works/ in the AO3 URL")
#     args = parser.parse_args()

#     try:
#         chapter = fetch_first_chapter(args.work_id)
#     except (ValueError, httpx.HTTPError) as error:
#         parser.exit(1, f"{parser.prog}: {error}\n")

#     print(chapter)
