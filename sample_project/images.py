from pathlib import Path

from PIL import Image

THUMBNAILS = Path("thumbnails")


def make_thumbnail(stream, name):
    THUMBNAILS.mkdir(exist_ok=True)
    target = THUMBNAILS / f"{Path(name).stem}.png"
    with Image.open(stream) as image:
        image.convert("RGB").resize((320, 240), Image.ANTIALIAS).save(target)
    return str(target)
