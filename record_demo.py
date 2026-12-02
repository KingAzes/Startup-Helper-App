"""
Diorite Automated Video Demo Recorder (Playwright + FFmpeg)
Usage:
    1. Make sure PostgreSQL is running and `python seed.py` has been executed.
    2. Start FastAPI (`uvicorn app.main:app --reload`) OR let this script auto-start it.
    3. Run: `python record_demo.py`
    4. Output video is saved cleanly as `diorite_demo.mp4` in the project root!
"""
import os
import shutil
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright

BASE_URL = "http://127.0.0.1:8000"
RAW_VIDEO_DIR = Path("demo_raw_video")
FINAL_MP4 = Path("diorite_demo.mp4")


def is_server_alive() -> bool:
    try:
        with urllib.request.urlopen(BASE_URL, timeout=2) as resp:
            return resp.status == 200
    except Exception:
        return False


def ensure_server():
    if is_server_alive():
        print("[=] FastAPI server already running at http://127.0.0.1:8000")
        return None
    print("[+] Starting Uvicorn server automatically...")
    proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8000"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    for _ in range(30):
        if is_server_alive():
            print("[+] Server is ready!")
            return proc
        time.sleep(0.5)
    raise RuntimeError("Could not start FastAPI server on port 8000.")


def convert_webm_to_mp4(webm_path: Path, mp4_path: Path):
    ffmpeg_bin = shutil.which("ffmpeg")
    if not ffmpeg_bin:
        try:
            import imageio_ffmpeg
            ffmpeg_bin = imageio_ffmpeg.get_ffmpeg_exe()
        except Exception:
            ffmpeg_bin = None

    if not ffmpeg_bin:
        print(f"[!] FFmpeg not found in PATH. Raw recording kept at: {webm_path}")
        print("    Install FFmpeg (e.g., `winget install Gyan.FFmpeg`) to auto-convert to .mp4.")
        return

    print(f"[+] Converting {webm_path.name} -> {mp4_path} using FFmpeg...")
    cmd = [
        ffmpeg_bin,
        "-y",
        "-i",
        str(webm_path),
        "-c:v",
        "libx264",
        "-preset",
        "fast",
        "-crf",
        "22",
        "-pix_fmt",
        "yuv420p",
        str(mp4_path),
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print(f"[OK] Clean demo video saved to: {mp4_path.resolve()}")


def smooth_scroll(page, distance: int, steps: int = 8):
    step_px = distance // steps
    for _ in range(steps):
        page.mouse.wheel(0, step_px)
        time.sleep(0.14)


def run_demo():
    server_proc = ensure_server()
    if RAW_VIDEO_DIR.exists():
        shutil.rmtree(RAW_VIDEO_DIR)
    RAW_VIDEO_DIR.mkdir(parents=True, exist_ok=True)

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=False, slow_mo=90)
            context = browser.new_context(
                viewport={"width": 1366, "height": 768},
                record_video_dir=str(RAW_VIDEO_DIR),
                record_video_size={"width": 1366, "height": 768},
            )
            page = context.new_page()

            # 1. Landing Page Showcase
            print("[1/9] Demonstrating Main Landing Page...")
            page.goto(f"{BASE_URL}/", wait_until="networkidle")
            time.sleep(1.5)
            smooth_scroll(page, 650)
            time.sleep(1.2)
            smooth_scroll(page, 750)
            time.sleep(1.4)
            smooth_scroll(page, 850)
            time.sleep(1.6)

            # 2. Contact Us Page
            print("[2/9] Demonstrating Contact Us Page...")
            page.goto(f"{BASE_URL}/contact", wait_until="networkidle")
            time.sleep(1.8)

            # 3. Login as Demo User & Showcase Skeleton Loading on Dashboard
            print("[3/9] Signing in as Demo User & capturing Skeleton Loader...")
            page.goto(f"{BASE_URL}/login", wait_until="networkidle")
            time.sleep(0.8)
            page.fill("#email", "user1@diorite.app")
            page.fill("#password", "user123123")
            time.sleep(0.6)
            page.click("#loginSubmitBtn")
            page.wait_for_url(f"{BASE_URL}/dashboard")
            # Pause to let skeleton shimmer transition clearly into real KPIs, Chart & Table
            time.sleep(2.2)

            # 4. Create New Startup Profit Prediction
            print("[4/9] Creating new startup profit simulation...")
            page.fill("#startupName", "Nebula Quantum AI - Demo")
            page.fill("#rdSpend", "148000")
            page.fill("#adminSpend", "112000")
            page.fill("#marketingSpend", "350000")
            page.select_option("#stateInput", "New York")
            time.sleep(0.8)
            page.click("#predictSubmitBtn")
            time.sleep(1.8)

            # 5. Search & Edit Prediction
            print("[5/9] Searching & updating simulation record...")
            smooth_scroll(page, 520)
            time.sleep(0.8)
            page.fill("#searchInput", "Nebula")
            time.sleep(1.2)
            page.click("button[data-edit-id]")
            time.sleep(1.0)
            page.fill("#editRdSpend", "160000")
            time.sleep(0.6)
            page.click("#saveEditBtn")
            time.sleep(1.6)

            # 6. Export CSV
            print("[6/9] Exporting predictions to CSV...")
            page.fill("#searchInput", "")
            time.sleep(0.8)
            with page.expect_download() as dl_info:
                page.click("#exportCsvBtn")
            dl = dl_info.value
            print(f"      Downloaded CSV: {dl.suggested_filename}")
            time.sleep(1.0)

            # 7. Delete the Demo Simulation via Custom Confirmation Modal
            print("[7/9] Deleting demo record via Custom Modal...")
            page.fill("#searchInput", "Nebula")
            time.sleep(0.9)
            page.click("button[data-delete-id]")
            time.sleep(1.0)
            page.click("#confirmDeleteBtn")
            time.sleep(1.5)
            page.fill("#searchInput", "")
            time.sleep(0.8)

            # 8. Edit Profile Page
            print("[8/9] Demonstrating Edit Profile & Password page...")
            page.goto(f"{BASE_URL}/profile", wait_until="networkidle")
            time.sleep(1.0)
            page.fill("#profCompany", "Northstar Venture Studio (Verified)")
            page.click("#saveProfileBtn")
            time.sleep(1.4)

            # 9. Forgot Password -> Admin Approval & Email Outbox
            print("[9/9] Demonstrating Forgot Password + Admin Approval...")
            page.goto(f"{BASE_URL}/logout", wait_until="networkidle")
            time.sleep(0.8)
            page.goto(f"{BASE_URL}/forgot-password", wait_until="networkidle")
            page.fill("#email", "user1@diorite.app")
            page.fill("#reason", "Demo password reset verification")
            time.sleep(0.7)
            page.click("button[type='submit']")
            time.sleep(1.6)

            # Sign in as Admin
            page.goto(f"{BASE_URL}/login", wait_until="networkidle")
            page.fill("#email", "HeroZes@diorite.app")
            page.fill("#password", "a+b1x1+b2x2+bnxn")
            time.sleep(0.6)
            page.click("#loginSubmitBtn")
            page.wait_for_url(f"{BASE_URL}/admin")
            time.sleep(1.4)

            approve_btn = page.locator("button[data-approve-id]").first
            if approve_btn.count() > 0:
                approve_btn.click()
                time.sleep(2.2)
                smooth_scroll(page, 500)
                time.sleep(2.0)

            video_path = Path(page.video.path())
            context.close()
            browser.close()

        convert_webm_to_mp4(video_path, FINAL_MP4)
    finally:
        if server_proc:
            server_proc.terminate()


if __name__ == "__main__":
    run_demo()
