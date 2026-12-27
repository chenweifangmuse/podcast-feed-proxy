#!/usr/bin/env python3
"""Fetch podcast RSS feeds, add required metadata, and write them to docs/."""

import sys
import time
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

AUTHOR = "秉八晚"
EMAIL = "chenweifangvv@gmail.com"
ITUNES_NS = "http://www.itunes.com/dtds/podcast-1.0.dtd"

FEEDS = [
    (
        "https://muse.ai/podcasts/feed/1472101435991678/04207ca4-dcf1-4aca-a79a-61de1f4c1f9f",
        Path("docs/gaoqian.xml"),
        "Business",
        "Entrepreneurship",
    ),
    (
        "https://muse.ai/podcasts/feed/1472101435991678/682b1d2f-6d6d-4d53-a115-9f33b5aff3db",
        Path("docs/fengxiang.xml"),
        "Society & Culture",
        None,
    ),
]

# Preserve common RSS namespace prefixes instead of letting ElementTree rename them.
for prefix, uri in {
    "itunes": ITUNES_NS,
    "content": "http://purl.org/rss/1.0/modules/content/",
    "atom": "http://www.w3.org/2005/Atom",
    "dc": "http://purl.org/dc/elements/1.1/",
    "sy": "http://purl.org/rss/1.0/modules/syndication/",
    "slash": "http://purl.org/rss/1.0/modules/slash/",
    "podcast": "https://podcastindex.org/namespace/1.0",
}.items():
    ET.register_namespace(prefix, uri)


def itunes(tag):
    return f"{{{ITUNES_NS}}}{tag}"


def set_text(parent, tag, text):
    element = parent.find(tag)
    if element is None:
        element = ET.SubElement(parent, tag)
    element.text = text
    return element


def fetch(url):
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": "podcast-feed-proxy/1.0 (+https://github.com/chenweifangmuse/podcast-feed-proxy)",
            "Accept": "application/rss+xml, application/xml, text/xml, */*",
        },
    )
    last_error = None
    for attempt in range(3):
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                return response.read()
        except Exception as error:
            last_error = error
            if attempt < 2:
                time.sleep(5 * (attempt + 1))
    raise RuntimeError(f"Failed to fetch {url}: {last_error}")


def transform(xml_bytes, category, subcategory=None):
    root = ET.fromstring(xml_bytes)
    channel = root.find("channel")
    if channel is None:
        raise ValueError("RSS feed has no channel element")

    set_text(channel, itunes("author"), AUTHOR)
    owner = channel.find(itunes("owner"))
    if owner is None:
        owner = ET.SubElement(channel, itunes("owner"))
    set_text(owner, itunes("name"), AUTHOR)
    set_text(owner, itunes("email"), EMAIL)
    set_text(channel, "language", "zh-cn")
    set_text(channel, "managingEditor", EMAIL)
    set_text(channel, "webMaster", EMAIL)

    # Replace any existing channel category with the configured category.
    for existing_category in channel.findall(itunes("category")):
        channel.remove(existing_category)
    category_element = ET.SubElement(channel, itunes("category"))
    category_element.set("text", category)
    if subcategory:
        subcategory_element = ET.SubElement(category_element, itunes("category"))
        subcategory_element.set("text", subcategory)

    # Add the author to every episode. Existing GUID elements are left untouched.
    for item in channel.findall("item"):
        set_text(item, itunes("author"), AUTHOR)

    ET.indent(root, space="  ")
    return ET.tostring(root, encoding="utf-8", xml_declaration=True) + b"\n"


def main():
    for url, output_path, category, subcategory in FEEDS:
        output = transform(fetch(url), category, subcategory)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_bytes(output)
        print(f"Wrote {output_path} from {url}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
