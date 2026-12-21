"""A local, decorative reading animation. No OCR or extra model calls."""
from base64 import b64encode
from io import BytesIO

from PIL import Image, ImageOps

from letterlens.design import bot


def reading_scene(photo, message, pause, resume):
    with Image.open(BytesIO(photo)) as source:
        source.thumbnail((1400, 1400))
        page = ImageOps.exif_transpose(source).convert("L")
    paper = ImageOps.fit(page, (900, 900), centering=(.5, .63))
    paper = ImageOps.autocontrast(paper, cutoff=1)
    buffer = BytesIO()
    paper.save(buffer, format="JPEG", quality=85)
    data = b64encode(buffer.getvalue()).decode("ascii")

    # Find rows of ink near each stop. Only the decorative highlights use these.
    ink = paper.point(lambda v: 255 if v < 130 else 0)
    marks = []
    stops = []
    for target, x, width in [(270, 53, 25), (430, 26, 24), (604, 48, 31)]:
        strip = ink.crop((0, target - 66, 900, target + 66))
        rows = strip.resize((1, 132), Image.Resampling.BOX)
        y = max(range(132), key=lambda i: rows.getpixel((0, i)) - abs(i - 66) * .12)
        top = (target - 66 + y) / 9 - 1.6
        stops.append(f"--row{len(stops)+1}:{top+1.6:.2f}")
        marks.append(f'<i style="top:{top:.2f}%;left:{x}%;width:{width}%"></i>')

    return f"""
    <div class="reading">
      <div class="reader">
        <input id="freeze-lens" type="checkbox" aria-label="{pause}">
        <div class="sheet" aria-hidden="true" style="{';'.join(stops)};--paper:url(data:image/jpeg;base64,{data})">
          <div class="print"></div>
          {''.join(marks)}
          <label for="freeze-lens" class="buddy">
            {bot("orbit")}
            <span class="play"></span>
          </label>
        </div>
        <div class="reading-status" role="status">{message}</div>
        <label class="motion" for="freeze-lens"><span>{pause}</span><span>{resume}</span></label>
      </div>
    </div>"""
