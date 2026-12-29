"""Screenshot dist/*.html with headless Chrome or Edge at desktop and phone width."""
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).parent
BROWSERS = [r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
            "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"]


def browser():
    for path in BROWSERS + [shutil.which(n) for n in ("google-chrome", "chromium", "msedge")]:
        if path and Path(path).is_file():
            return path
    raise SystemExit("No Chrome or Edge found")


def run(exe, work, *args):
    return subprocess.run(
        [exe, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-first-run",
         "--allow-file-access-from-files", "--force-device-scale-factor=1",
         f"--user-data-dir={work / 'profile'}", *args],
        capture_output=True, text=True, encoding="utf-8", timeout=60).stdout


def themed(work, email, theme):
    """Copy an email with its dark media query forced on or off, ignoring the OS setting."""
    copy = work / theme / email.name
    shutil.copytree(ROOT / "dist" / "images", copy.parent / "images", dirs_exist_ok=True)
    query = "@media all" if theme == "dark" else "@media not all"
    copy.write_text(email.read_text(encoding="utf-8").replace(
        "@media (prefers-color-scheme: dark)", query), encoding="utf-8")
    return copy


def shoot(exe, work, name, email, width):
    # An iframe gives a true phone viewport: desktop Chrome will not open a window that narrow.
    page = work / f"{name}.html"
    window = max(width, 700)
    page.write_text(
        f'<!DOCTYPE html><body style="margin:0;background:#d8d4cc">'
        f'<iframe id="f" src="{email.as_uri()}" style="display:block;margin:0 auto;border:0;'
        f'width:{width}px;height:100px"></iframe><script>f.onload=()=>{{'
        f"const h=Math.ceil(f.contentDocument.body.getBoundingClientRect().height);"
        f"f.style.height=h+'px';document.title='H='+h}}</script>", encoding="utf-8")
    dom = run(exe, work, f"--window-size={window},900", "--virtual-time-budget=3000",
              "--dump-dom", page.as_uri())
    height = int(re.search(r"<title>H=(\d+)", dom)[1])
    target = ROOT / "previews" / f"{name}.png"
    run(exe, work, f"--window-size={window},{height}", "--virtual-time-budget=3000",
        f"--screenshot={target}", page.as_uri())
    print(f"{target.name}: {width}px wide, {height}px tall")


def main():
    exe = browser()
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        work = Path(folder)
        (ROOT / "previews").mkdir(exist_ok=True)
        for email in sorted((ROOT / "dist").glob("*.html")):
            light = themed(work, email, "light")
            shoot(exe, work, f"{email.stem}-desktop", light, 700)
            shoot(exe, work, f"{email.stem}-phone", light, 390)
            shoot(exe, work, f"{email.stem}-dark", themed(work, email, "dark"), 700)


if __name__ == "__main__":
    main()
