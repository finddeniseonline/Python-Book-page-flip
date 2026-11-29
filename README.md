# Python Book page flip

**Creator: Denise Barnes**

Turn a PDF into a silent MP4 that opens like a book. The paper bends around a central spine, casts a moving shadow, and shows the next printed page on its reverse. The book closes and rotates back to the front cover. Try the built-in *Moon Garden* field guide first. Its plants, words, and illustrations were created for this sample.

[Watch or download the 13.5-second demo](examples/moon-garden.mp4).

## Set up

1. Install Python 3.10 or newer and FFmpeg with the H.264 encoder libx264. On macOS with Homebrew, run `brew install ffmpeg`. On Ubuntu, run `sudo apt install ffmpeg`. On Windows, install an FFmpeg build and add its bin folder to PATH. Open a new terminal and run `ffmpeg -version`.
2. Download this repository using **Code → Download ZIP** and extract it, or clone it with Git. Open a terminal in the folder containing `page_flip.py`.
3. Create a virtual environment and install the two Python packages.

macOS or Linux:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Windows PowerShell:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

On Windows use `.\.venv\Scripts\python.exe` in place of `python` in the examples below.

## Make your first video

```sh
python page_flip.py
```

Open **moon-garden.mp4** in the same folder. The first PDF page acts as the front cover. Blank endpapers and a solid back cover are added automatically. All rendering happens on your computer.

## Use your own pages

```sh
python page_flip.py --pdf "field notes.pdf" --output "videos/field-notes.mp4" --hold 2.5 --turn 1.2
```

The output folder is created automatically. Choose a fresh filename to keep an earlier render. A successful export replaces any existing file at the output path. Use a short, unlocked PDF for a first test. Landscape and mixed-size pages are fitted inside a portrait page with margins. Pages are loaded into memory, so start with a short excerpt for large books.

## Customize the animation

| Change | Where to edit |
|---|---|
| Leave more time to read | Increase `--hold` (seconds per spread). |
| Make turns quicker | Reduce `--turn` (seconds per turn). |
| Change the fictional artwork | Edit `demo_pages()`. All illustrations use Pillow drawing commands. |
| Change the book size | Adjust `PAGE` and `FRAME` together. Leave space for two pages and the lifted edge. Use even frame dimensions for H.264. |
| Change the paper motion | In `turn()`, the tilt of each vertical strip determines the bend. The blurred shadow follows the moving edge. |

The default video is 680 × 560 at 30 fps. If FFmpeg reports “Unknown encoder 'libx264'”, install a build that includes libx264. Run `python page_flip.py --help` to see the available options.

## Reuse

The code and original demo artwork are available under the [MIT License](LICENSE). Keep the copyright and license notice with redistributed copies.
