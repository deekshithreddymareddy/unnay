# SPDX-License-Identifier: AGPL-3.0-or-later
"""The name of the site, kept in one place.

To change the word after the name, change TAG here. Then draw the pictures
again with  python scripts/build_images.py  and make new posts with
python -m vama_web.posts, because a picture keeps the name it was drawn with.
"""

NAME = "Unnay"
TAG = "Astro"
SITE_NAME = f"{NAME} {TAG}"
# The start of every file name that a visitor downloads.
FILE_START = NAME.lower()
