"""Render a PDF or a fictional pocket field guide as a silent page-turn film."""
import argparse
import math
from pathlib import Path
import shutil
import subprocess
import tempfile

import pypdfium2 as pdfium
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps

PAGE = (300, 450)
FRAME = (680, 560)
FPS = 30
PAPER = "#fff9eb"
INK = "#123e43"
GOLD = "#e4bb70"


def demo_pages():
    """All illustrations and text are generated locally."""
    pages = []
    entries = [
        ("Moon Garden", "A fictional pocket field guide", "cover"),
        ("Moon fern", "Look for paired silver leaves.", "fern"),
        ("Lantern seed", "A golden pod opens at dusk.", "seed"),
        ("Night bloom", "Five petals face the moon.", "bloom"),
    ]
    for title, caption, kind in entries:
        page = Image.new("RGB", PAGE, INK if kind == "cover" else PAPER)
        draw = ImageDraw.Draw(page)
        color = PAPER if kind == "cover" else INK
        draw.text((20, 39), title, fill=color, font=ImageFont.load_default(size=36))
        draw.text((20, 95), caption, fill=color, font=ImageFont.load_default(size=16))
        if kind == "fern":
            draw.line((90, 335, 197, 173), fill=INK, width=4)
            for n in range(6):
                x, y = 102 + n * 15, 310 - n * 24
                draw.ellipse((x-37, y-26, x, y), fill="#57846a")
                draw.ellipse((x, y-5, x+39, y+12), fill="#74997e")
        elif kind == "bloom":
            for n in range(5):
                angle = n * math.tau / 5
                x, y = 150 + 45*math.cos(angle), 245 + 45*math.sin(angle)
                draw.ellipse((x-26, y-26, x+26, y+26), fill="#a97491")
            draw.ellipse((131, 226, 169, 264), fill=GOLD)
        else:
            draw.ellipse((84, 169, 216, 301), fill=GOLD)
            if kind == "cover":
                draw.ellipse((112, 151, 230, 274), fill=INK)
        draw.line((20, 398, 279, 398), fill=GOLD, width=2)
        pages.append(page)
    return pages


def read_pdf(path):
    pages = []
    with pdfium.PdfDocument(path) as doc:
        for page in doc:
            scale = min(w / s for w, s in zip(PAGE, page.get_size()))
            bitmap = page.render(scale=scale)
            try:
                pages.append(ImageOps.pad(bitmap.to_pil().convert("RGB"), PAGE, color=PAPER))
            finally:
                bitmap.close()
                page.close()
    if not pages:
        raise ValueError("The PDF contains no pages.")
    return pages


def turn(pages, index, progress):
    """Project curved vertical strips around the spine, using both page faces."""
    w, h = PAGE
    eased = progress**2 * (3 - 2 * progress)
    angle = math.pi * eased
    spine = FRAME[0] // 2
    if index == 0:
        spine -= round(w * (1-eased) / 2)
    closing = index + 2 >= len(pages)
    if closing:
        spine += round(w * eased / 2)
    top = (FRAME[1] - h) // 2
    frame = Image.new("RGB", FRAME, "#e3d6bb")
    if index:
        frame.paste(pages[index-1], (spine-w, top))
    if not closing:
        frame.paste(pages[index+2], (spine, top))
    if progress in (0, 1):
        frame.paste(pages[index + int(progress)], (spine - round(w*progress), top))
        return frame

    lift = math.sin(angle)
    shadow = Image.new("L", FRAME)
    edge = spine + w * math.cos(angle) + w * .14 * lift
    ImageDraw.Draw(shadow).rectangle(
        (min(edge, spine), top+5, max(edge, spine), top+h+5), fill=round(82*lift)
    )
    frame.paste("#554c40", (0, 0, *FRAME), shadow.filter(ImageFilter.GaussianBlur(9)))
    x = depth = 0
    strips = []
    for start in range(0, w, 3):
        end = min(start+3, w)
        tilt = angle + .55 * lift * (1 - (start+end)/w)
        cosine = math.cos(tilt)
        left = x / (1-depth/(5*w))
        x += (end-start) * cosine
        depth += (end-start) * math.sin(tilt)
        perspective = 1 / (1-depth/(5*w))
        right = x * perspective
        face = pages[index] if cosine >= 0 else pages[index+1]
        bounds = (start, 0, end, h) if cosine >= 0 else (w-end, 0, w-start, h)
        strip = face.crop(bounds).resize(
            (max(1, abs(round(right)-round(left))+1), round(h*perspective)),
            Image.Resampling.BILINEAR,
        )
        strip = ImageEnhance.Brightness(strip).enhance(1-.19*math.sin(tilt)**2)
        position = (spine+round(min(left, right)), (FRAME[1]-strip.height)//2)
        strips.append((depth, strip, position))
    for _, strip, position in sorted(strips, key=lambda item: item[0]):
        frame.paste(strip, position)
    return frame


def frames(content, hold, duration):
    blank = Image.new("RGB", PAGE, PAPER)
    pages = [content[0], blank, *content[1:], blank]
    if len(pages) % 2 == 0:
        pages.append(blank)
    back = Image.new("RGB", PAGE, INK)
    pages.append(back)
    pause = max(1, round(hold*FPS))
    steps = max(2, round(duration*FPS))
    for index in range(0, len(pages)-1, 2):
        yield turn(pages, index, 0), pause
        for step in range(1, steps+1):
            yield turn(pages, index, step/steps), 1
    for step in range(steps+1):
        angle = math.pi * step / steps
        width = max(1, round(PAGE[0]*abs(math.cos(angle))))
        face = back if step < steps/2 else content[0]
        frame = Image.new("RGB", FRAME, "#e3d6bb")
        frame.paste(face.resize((width, PAGE[1])), ((FRAME[0]-width)//2, (FRAME[1]-PAGE[1])//2))
        yield frame, pause if step == steps else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pdf", type=Path, help="Input PDF. Omit to use the fictional demo.")
    parser.add_argument("--output", type=Path, default=Path("moon-garden.mp4"))
    parser.add_argument("--hold", type=float, default=1.5, help="Seconds to hold each spread.")
    parser.add_argument("--turn", type=float, default=1.2, help="Seconds per page turn.")
    args = parser.parse_args()
    if any(not math.isfinite(n) or n <= 0 for n in (args.hold, args.turn)):
        parser.error("Timing values must be positive, finite seconds.")
    if args.output.suffix.lower() != ".mp4":
        parser.error("Choose an output name ending in .mp4.")
    if not shutil.which("ffmpeg"):
        parser.error("Install FFmpeg and verify that ffmpeg -version works.")
    content = read_pdf(args.pdf) if args.pdf else demo_pages()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=args.output.parent) as temp:
        movie = Path(temp) / "render.mp4"
        command = ["ffmpeg", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                   "-s", f"{FRAME[0]}x{FRAME[1]}", "-r", str(FPS), "-i", "-",
                   "-c:v", "libx264", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(movie)]
        with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
            for image, count in frames(content, args.hold, args.turn):
                pixels = image.tobytes()
                for _ in range(count):
                    encoder.stdin.write(pixels)
            encoder.stdin.close()
            if encoder.wait():
                raise SystemExit("FFmpeg failed. Check the encoder message above.")
        movie.replace(args.output)
    print(f"Created {args.output}")


if __name__ == "__main__":
    main()
