"""
╔══════════════════════════════════════════════════════════╗
║          HotTreo Discord Spammer v3.0                    ║
║  Chế độ: [1] Webhook  [2] User Token  [3] Bot Token      ║
║  - Nội dung: đọc toàn bộ treo.txt → 1 tin nhắn          ║
║  - Đa luồng: mỗi token/webhook chạy song song           ║
╚══════════════════════════════════════════════════════════╝
"""

import requests
import time
import random
import os
import sys
import threading
from datetime import datetime
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.prompt import Prompt, Confirm
from rich.live import Live
from rich.text import Text
from rich import box
from colorama import init

init(autoreset=True)
console = Console()

# ═══════════════════════════════════════════════════════════════
#  BANNER
# ═══════════════════════════════════════════════════════════════
BANNER = """[bright_blue]
  ██╗  ██╗ ██████╗ ████████╗    ████████╗██████╗ ███████╗ ██████╗
  ██║  ██║██╔═══██╗╚══██╔══╝    ╚══██╔══╝██╔══██╗██╔════╝██╔═══██╗
  ███████║██║   ██║   ██║          ██║   ██████╔╝█████╗  ██║   ██║
  ██╔══██║██║   ██║   ██║          ██║   ██╔══██╗██╔══╝  ██║   ██║
  ██║  ██║╚██████╔╝   ██║          ██║   ██║  ██║███████╗╚██████╔╝
  ╚═╝  ╚═╝ ╚═════╝    ╚═╝          ╚═╝   ╚═╝  ╚═╝╚══════╝ ╚═════╝[/bright_blue]
[magenta]   Discord Spammer v3.0  ·  Webhook / User Token / Bot Token[/magenta]
  [grey50]──────────────────────────────────────────────────────────[/grey50]"""


def print_banner():
    os.system("cls" if os.name == "nt" else "clear")
    console.print(BANNER)
    console.print()


# ═══════════════════════════════════════════════════════════════
#  HELPERS (UI)
# ═══════════════════════════════════════════════════════════════

def ask(prompt: str, default: str = "") -> str:
    val = Prompt.ask(f"[bright_blue]│[/bright_blue] [cyan]{prompt}[/cyan]", default=default)
    return val.strip()

def section(title: str):
    console.print(f"\n[bright_blue]┌─[/bright_blue] [bold white]{title}[/bold white]")

def ok_msg(msg: str):
    console.print(f"[bright_blue]│[/bright_blue] [bright_green]✓[/bright_green] {msg}")

def warn_msg(msg: str):
    console.print(f"[bright_blue]│[/bright_blue] [yellow]⚠[/yellow]  {msg}")

def err_msg(msg: str):
    console.print(f"[bright_blue]│[/bright_blue] [bright_red]✗[/bright_red] {msg}")


# ═══════════════════════════════════════════════════════════════
#  FILE LOADERS
# ═══════════════════════════════════════════════════════════════

def load_message(path: str = "treo.txt") -> str:
    """Đọc TOÀN BỘ nội dung file, ghép thành 1 tin nhắn duy nhất."""
    if not os.path.exists(path):
        err_msg(f"Không tìm thấy file: {path}"); sys.exit(1)
    with open(path, "r", encoding="utf-8") as f:
        content = f.read().strip()
    if not content:
        err_msg(f"File {path} rỗng!"); sys.exit(1)
    return content


def load_lines(path: str) -> list:
    """Đọc từng dòng của file (dùng cho token/webhook list)."""
    if not os.path.exists(path):
        err_msg(f"Không tìm thấy file: {path}"); sys.exit(1)
    with open(path, "r", encoding="utf-8") as f:
        lines = [l.strip() for l in f if l.strip()]
    if not lines:
        err_msg(f"File {path} không có dữ liệu!"); sys.exit(1)
    return lines


# ═══════════════════════════════════════════════════════════════
#  DISCORD API  ─  3 chế độ
# ═══════════════════════════════════════════════════════════════

# ── Webhook ──────────────────────────────────────────────────
def check_webhook(url: str) -> dict | None:
    """Kiểm tra webhook URL có hợp lệ không."""
    try:
        r = requests.get(url, timeout=8)
        return r.json() if r.status_code == 200 else None
    except Exception:
        return None


def send_via_webhook(url: str, content: str,
                     username: str = "HotTreo", avatar_url: str = "") -> tuple[bool, str]:
    """Gửi tin nhắn qua Webhook URL."""
    payload = {"content": content, "username": username}
    if avatar_url:
        payload["avatar_url"] = avatar_url
    try:
        r = requests.post(url, json=payload, timeout=10)
        if r.status_code in (200, 204):
            return True, "OK"
        if r.status_code == 429:
            try:
                retry_after = r.json().get("retry_after", 1.0)
            except Exception:
                retry_after = 1.0
            return False, f"RATELIMIT:{retry_after}"
        if r.status_code == 404:
            return False, "WEBHOOK_DELETED"
        return False, f"HTTP_{r.status_code}"
    except requests.exceptions.Timeout:
        return False, "TIMEOUT"
    except requests.exceptions.ConnectionError:
        return False, "CONN_ERROR"
    except Exception as e:
        return False, f"ERR:{e}"


# ── Token (User / Bot) ────────────────────────────────────────
def check_token(token: str, is_bot: bool) -> dict | None:
    """Xác thực token User hoặc Bot, trả về thông tin nếu hợp lệ."""
    auth = f"Bot {token}" if is_bot else token
    try:
        r = requests.get(
            "https://discord.com/api/v9/users/@me",
            headers={
                "Authorization": auth,
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
            },
            timeout=8,
        )
        return r.json() if r.status_code == 200 else None
    except Exception:
        return None


def send_via_token(token: str, channel_id: str,
                   content: str, is_bot: bool) -> tuple[bool, str]:
    """Gửi tin nhắn qua Channel API (User Token hoặc Bot Token)."""
    auth = f"Bot {token}" if is_bot else token
    try:
        r = requests.post(
            f"https://discord.com/api/v9/channels/{channel_id}/messages",
            headers={
                "Authorization": auth,
                "Content-Type": "application/json",
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
            },
            json={"content": content, "tts": False},
            timeout=10,
        )
        if r.status_code == 200:
            return True, "OK"
        if r.status_code == 429:
            try:
                retry_after = r.json().get("retry_after", 1.0)
            except Exception:
                retry_after = 1.0
            return False, f"RATELIMIT:{retry_after}"
        if r.status_code == 401:
            return False, "INVALID_TOKEN"
        if r.status_code == 403:
            return False, "FORBIDDEN"
        if r.status_code == 404:
            return False, "NOT_FOUND"
        return False, f"HTTP_{r.status_code}"
    except requests.exceptions.Timeout:
        return False, "TIMEOUT"
    except requests.exceptions.ConnectionError:
        return False, "CONN_ERROR"
    except Exception as e:
        return False, f"ERR:{e}"


# ═══════════════════════════════════════════════════════════════
#  SHARED STATS
# ═══════════════════════════════════════════════════════════════

class Stats:
    def __init__(self, mode: str):
        self.lock        = threading.Lock()
        self.sent        = 0
        self.failed      = 0
        self.start       = time.time()
        self.logs        = []
        self.worker_stats = {}   # label -> {sent, failed, status}
        self.running     = True
        self.mode        = mode  # "webhook" | "user" | "bot"

    def log(self, level: str, msg: str):
        ts = datetime.now().strftime("%H:%M:%S")
        with self.lock:
            self.logs.append((ts, level, msg))
            if len(self.logs) > 150:
                self.logs.pop(0)

    def elapsed(self) -> str:
        e = int(time.time() - self.start)
        return f"{e//60:02d}:{e%60:02d}"

    def rate(self) -> int:
        e = (time.time() - self.start) / 60
        return int(self.sent / e) if e > 0 else 0

    def mode_badge(self) -> str:
        return {
            "webhook": "[bright_yellow]🔗 WEBHOOK[/bright_yellow]",
            "user":    "[bright_cyan]👤 USER TOKEN[/bright_cyan]",
            "bot":     "[bright_green]🤖 BOT TOKEN[/bright_green]",
        }.get(self.mode, self.mode)

    def make_panel(self, targets: list, labels: list,
                   limit: int, msg_preview: str) -> Panel:
        LC = {"OK": "bright_green", "WARN": "yellow",
              "ERR": "bright_red",  "INFO": "bright_cyan", "SYS": "grey70"}

        # Overview
        ov = Table(box=box.SIMPLE, show_header=False, padding=(0, 1))
        ov.add_column("", style="grey70", min_width=18)
        ov.add_column("", style="white", justify="right")
        ov.add_row("🚀 Chế độ",        self.mode_badge())
        ov.add_row("✅ Tổng đã gửi",   f"[bright_green]{self.sent}[/bright_green]")
        ov.add_row("❌ Tổng lỗi",      f"[bright_red]{self.failed}[/bright_red]")
        ov.add_row("⚡ Tốc độ",        f"[bright_cyan]{self.rate()} tin/phút[/bright_cyan]")
        ov.add_row("⏱ Thời gian",      f"[yellow]{self.elapsed()}[/yellow]")
        target_lbl = "Webhook" if self.mode == "webhook" else "Kênh"
        ov.add_row(f"📡 {target_lbl}", f"[bright_blue]{len(targets)}[/bright_blue]")
        ov.add_row("🔑 Workers",        f"[magenta]{len(labels)}[/magenta]")
        if limit > 0:
            pct = min(100, int(self.sent / limit * 100))
            ov.add_row("🎯 Tiến độ",   f"[yellow]{self.sent}/{limit} ({pct}%)[/yellow]")

        # Worker table
        wt = Table(box=box.SIMPLE, show_header=True, padding=(0, 1), border_style="grey30")
        wt.add_column("Worker",      style="magenta",     no_wrap=True, max_width=22)
        wt.add_column("Gửi",        style="bright_green", justify="right", width=7)
        wt.add_column("Lỗi",        style="bright_red",   justify="right", width=6)
        wt.add_column("Trạng thái", style="white",        no_wrap=True, max_width=22)
        with self.lock:
            ws = dict(self.worker_stats)
        for lbl in labels:
            info = ws.get(lbl, {"sent": 0, "failed": 0, "status": "⏳ Chờ…"})
            wt.add_row(lbl, str(info["sent"]), str(info["failed"]), info["status"])

        # Log
        with self.lock:
            recent = list(self.logs[-16:])
        log_lines = [
            f"[grey50]{ts_}[/grey50] [{LC.get(lvl,'white')}]{msg}[/{LC.get(lvl,'white')}]"
            for ts_, lvl, msg in recent
        ]
        log_text = "\n".join(log_lines) if log_lines else "[grey50]Chưa có log…[/grey50]"

        sc = "bright_green" if self.running else "bright_red"
        st = "● RUNNING" if self.running else "■ STOPPED"
        preview = msg_preview[:100] + ("…" if len(msg_preview) > 100 else "")

        body = (
            f"[bold grey70]── Tổng Quan ──[/bold grey70]\n{ov}\n"
            f"[bold grey70]── Tin nhắn đang gửi ──[/bold grey70]\n[white]{preview}[/white]\n\n"
            f"[bold grey70]── Worker Status ──[/bold grey70]\n{wt}\n"
            f"[bold grey70]── Live Log ──[/bold grey70]\n{log_text}"
        )
        return Panel(
            body,
            title="[bright_blue]⚡ HotTreo Discord Spammer v3.0[/bright_blue]",
            subtitle=f"[{sc}]{st}[/{sc}]  [grey50]Ctrl+C để dừng[/grey50]",
            border_style="bright_blue",
            padding=(1, 2),
        )


# ═══════════════════════════════════════════════════════════════
#  GENERIC WORKER LOGIC (dùng chung cho cả 3 chế độ)
# ═══════════════════════════════════════════════════════════════

def _handle_result(ok: bool, result: str, label: str, target_id: str,
                   token_or_url: str, content: str, is_bot: bool,
                   mode: str, stats: Stats) -> None:
    """Xử lý kết quả sau khi gửi tin nhắn, cập nhật stats."""
    if ok:
        stats.sent += 1
        with stats.lock:
            stats.worker_stats[label]["sent"] += 1
            cnt = stats.worker_stats[label]["sent"]
            stats.worker_stats[label]["status"] = f"✅ #{cnt}"
        stats.log("OK", f"[{label}] ✅ gửi thành công")

    elif result.startswith("RATELIMIT:"):
        wait = float(result.split(":")[1])
        with stats.lock:
            stats.worker_stats[label]["status"] = f"⏳ RL {wait:.1f}s"
        stats.log("WARN", f"[{label}] Rate limit! Chờ {wait:.1f}s…")
        time.sleep(wait)
        # Retry
        if mode == "webhook":
            ok2, _ = send_via_webhook(token_or_url, content)
        else:
            ok2, _ = send_via_token(token_or_url, target_id, content, is_bot)
        if ok2:
            stats.sent += 1
            with stats.lock:
                stats.worker_stats[label]["sent"] += 1
                stats.worker_stats[label]["status"] = "✅ Retry OK"
            stats.log("OK", f"[{label}] ✅ (retry)")
        else:
            stats.failed += 1
            with stats.lock:
                stats.worker_stats[label]["failed"] += 1
                stats.worker_stats[label]["status"] = "❌ Retry fail"
            stats.log("ERR", f"[{label}] Retry thất bại")

    elif result in ("INVALID_TOKEN",):
        with stats.lock:
            stats.worker_stats[label]["status"] = "🚫 Token lỗi"
        stats.log("ERR", f"[{label}] Token không hợp lệ! Dừng worker.")
        raise SystemExit("INVALID_TOKEN")

    elif result == "WEBHOOK_DELETED":
        with stats.lock:
            stats.worker_stats[label]["status"] = "🚫 Webhook đã xóa"
        stats.log("ERR", f"[{label}] Webhook không còn tồn tại! Dừng worker.")
        raise SystemExit("WEBHOOK_DELETED")

    elif result == "FORBIDDEN":
        stats.failed += 1
        with stats.lock:
            stats.worker_stats[label]["failed"] += 1
            stats.worker_stats[label]["status"] = "🚫 Forbidden"
        stats.log("WARN", f"[{label}] Không có quyền gửi!")

    elif result == "NOT_FOUND":
        stats.failed += 1
        with stats.lock:
            stats.worker_stats[label]["failed"] += 1
            stats.worker_stats[label]["status"] = "❓ Not found"
        stats.log("WARN", f"[{label}] Kênh không tồn tại!")

    else:
        stats.failed += 1
        with stats.lock:
            stats.worker_stats[label]["failed"] += 1
            stats.worker_stats[label]["status"] = f"⚠ {result}"
        stats.log("WARN", f"[{label}] Lỗi: {result}")


# ── Webhook Worker ────────────────────────────────────────────
def webhook_worker(url: str, label: str, message: str,
                   delay: float, jitter: float, limit: int,
                   stop_evt: threading.Event, stats: Stats,
                   wh_username: str):
    with stats.lock:
        stats.worker_stats[label] = {"sent": 0, "failed": 0, "status": "🟢 Running"}
    stats.log("INFO", f"[{label}] Webhook worker bắt đầu")

    try:
        while not stop_evt.is_set():
            ok, result = send_via_webhook(url, message, username=wh_username)
            _handle_result(ok, result, label, url, url, message,
                           False, "webhook", stats)

            if limit > 0 and stats.sent >= limit:
                stats.log("SYS", f"Đạt giới hạn {limit} tin.")
                stop_evt.set(); break

            if not stop_evt.is_set():
                j = random.uniform(-jitter, jitter) if jitter > 0 else 0
                stop_evt.wait(max(0.3, delay + j))
    except SystemExit:
        pass

    with stats.lock:
        stats.worker_stats[label]["status"] = "⏹ Stopped"
    stats.log("SYS", f"[{label}] Đã dừng.")


# ── Token Worker (User / Bot) ─────────────────────────────────
def token_worker(token: str, label: str, channels: list,
                 message: str, delay: float, jitter: float,
                 limit: int, stop_evt: threading.Event,
                 stats: Stats, is_bot: bool):
    with stats.lock:
        stats.worker_stats[label] = {"sent": 0, "failed": 0, "status": "🟢 Running"}
    stats.log("INFO", f"[{label}] Token worker bắt đầu — {len(channels)} kênh")

    try:
        while not stop_evt.is_set():
            for ch in channels:
                if stop_evt.is_set(): break
                ok, result = send_via_token(token, ch, message, is_bot)
                _handle_result(ok, result, label, ch, token, message,
                               is_bot, "bot" if is_bot else "user", stats)

            if limit > 0 and stats.sent >= limit:
                stats.log("SYS", f"Đạt giới hạn {limit} tin.")
                stop_evt.set(); break

            if not stop_evt.is_set():
                j = random.uniform(-jitter, jitter) if jitter > 0 else 0
                stop_evt.wait(max(0.3, delay + j))
    except SystemExit:
        pass

    with stats.lock:
        stats.worker_stats[label]["status"] = "⏹ Stopped"
    stats.log("SYS", f"[{label}] Đã dừng.")


# ═══════════════════════════════════════════════════════════════
#  SETUP HELPERS
# ═══════════════════════════════════════════════════════════════

def setup_message() -> str:
    """Bước chung: tải nội dung từ treo.txt."""
    section("NỘI DUNG — Tải từ treo.txt")
    treo_file = ask("Đường dẫn file treo.txt", "treo.txt")
    message   = load_message(treo_file)

    char_count = len(message)
    if char_count > 2000:
        warn_msg(f"Nội dung {char_count} ký tự — tự cắt xuống 2000!")
        message    = message[:2000]
        char_count = 2000

    ok_msg(f"Đã tải: [bright_green]{char_count}[/bright_green] ký tự")
    console.print(Panel(
        f"[white]{message[:300]}{'…' if len(message)>300 else ''}[/white]",
        title=f"[grey70]Preview ({char_count} ký tự)[/grey70]",
        border_style="grey30", padding=(0, 2),
    ))
    return message


def setup_settings() -> tuple[float, float, int]:
    """Bước chung: cài đặt delay, jitter, limit."""
    section("CÀI ĐẶT SPAM")
    delay_s  = float(ask("Delay giữa mỗi vòng (giây)", "1.5"))
    jitter_s = float(ask("Jitter ngẫu nhiên ± (giây, 0=tắt)", "0.3"))
    limit    = int(ask("Giới hạn tổng tin nhắn (0 = vô hạn)", "0"))
    return delay_s, jitter_s, limit


def run_spam(stats: Stats, threads: list, labels: list,
             targets: list, limit: int, message: str):
    """Khởi động và live-monitor tất cả workers."""
    for t in threads:
        t.start()

    stop_evt_ref = None  # không cần, các worker tự xử lý stop_evt

    try:
        with Live(
            stats.make_panel(targets, labels, limit, message),
            refresh_per_second=5,
            console=console,
        ) as live:
            while any(t.is_alive() for t in threads):
                live.update(stats.make_panel(targets, labels, limit, message))
                time.sleep(0.2)
            stats.running = False
            live.update(stats.make_panel(targets, labels, limit, message))
    except KeyboardInterrupt:
        stats.running = False
        console.print("\n[yellow]⏹ Ctrl+C — Đang chờ workers dừng…[/yellow]")
        for t in threads:
            t.join(timeout=3)

    # Kết quả
    console.print()
    res = Table(box=box.ROUNDED, border_style="bright_green", show_header=False, padding=(0, 2))
    res.add_column("", style="grey70")
    res.add_column("", style="white", justify="right")
    res.add_row("✅ Tổng đã gửi",   f"[bright_green]{stats.sent}[/bright_green]")
    res.add_row("❌ Tổng thất bại", f"[bright_red]{stats.failed}[/bright_red]")
    res.add_row("⚡ Tốc độ TB",     f"[bright_cyan]{stats.rate()} tin/phút[/bright_cyan]")
    res.add_row("⏱ Tổng thời gian", f"[yellow]{stats.elapsed()}[/yellow]")
    console.print(Panel(res, title="[bright_green]✅ KẾT QUẢ CUỐI[/bright_green]",
                        border_style="bright_green"))
    console.print()


# ═══════════════════════════════════════════════════════════════
#  CHẾ ĐỘ 1 — WEBHOOK
# ═══════════════════════════════════════════════════════════════

def mode_webhook():
    console.print(Panel(
        "[bright_yellow]🔗 Chế độ WEBHOOK[/bright_yellow]\n"
        "[grey70]Gửi tin qua Webhook URL — không cần token Discord.\n"
        "Đọc danh sách webhook từ file webhooks.txt (mỗi dòng 1 URL).[/grey70]",
        border_style="bright_yellow", padding=(0, 2)
    ))

    # Load webhooks
    section("BƯỚC 1 — Tải webhooks.txt")
    wh_file  = ask("Đường dẫn file webhooks.txt", "webhooks.txt")
    raw_urls = load_lines(wh_file)
    ok_msg(f"Tìm thấy [bright_yellow]{len(raw_urls)}[/bright_yellow] webhook URL")

    # Validate
    console.print(f"[bright_blue]│[/bright_blue] [grey70]Đang kiểm tra {len(raw_urls)} webhook…[/grey70]")
    valid_wh = []
    for i, url in enumerate(raw_urls):
        if not url.startswith("https://discord.com/api/webhooks/"):
            warn_msg(f"URL #{i+1} không phải webhook Discord — bỏ qua")
            continue
        info = check_webhook(url)
        label = f"WH{i+1}"
        if info:
            name = info.get("name", "?")
            wid  = info.get("id",   "?")
            label = f"WH{i+1}·{name}"
            ok_msg(f"[bright_yellow]{label}[/bright_yellow]  [grey50](ID: {wid})[/grey50]")
            valid_wh.append((url, label))
        else:
            warn_msg(f"Webhook #{i+1} không hợp lệ hoặc đã bị xóa — bỏ qua")

    if not valid_wh:
        err_msg("Không có webhook hợp lệ!"); sys.exit(1)
    ok_msg(f"[bright_green]{len(valid_wh)}[/bright_green] / {len(raw_urls)} webhook hợp lệ")

    # Username hiển thị
    wh_username = ask("Tên hiển thị khi gửi (Webhook username)", "HotTreo")

    # Nội dung + cài đặt
    message          = setup_message()
    delay_s, jit, lim = setup_settings()

    # Confirm
    console.print()
    cfg = Table(box=box.ROUNDED, border_style="bright_yellow", show_header=False, padding=(0,2))
    cfg.add_column("", style="grey70"); cfg.add_column("", style="white")
    cfg.add_row("🔗 Webhook hợp lệ", f"[bright_yellow]{len(valid_wh)}[/bright_yellow]")
    cfg.add_row("👤 Username",        wh_username)
    cfg.add_row("💬 Độ dài tin",      f"[bright_cyan]{len(message)}[/bright_cyan] ký tự")
    cfg.add_row("⏱ Delay/Jitter",    f"{delay_s}s ± {jit}s")
    cfg.add_row("🎯 Giới hạn",        f"{lim} tin" if lim > 0 else "[yellow]Vô hạn[/yellow]")
    cfg.add_row("🚀 Luồng",           f"[bright_green]{len(valid_wh)} workers song song[/bright_green]")
    console.print(Panel(cfg, title="[yellow]📋 Xác Nhận Cấu Hình — WEBHOOK[/yellow]", border_style="yellow"))

    if not Confirm.ask("\n[yellow]  Bắt đầu spam?[/yellow]", default=True):
        console.print("[grey70]Đã hủy.[/grey70]"); sys.exit(0)

    # Chạy
    stats    = Stats("webhook")
    stop_evt = threading.Event()
    threads  = []
    labels   = []

    for url, label in valid_wh:
        labels.append(label)
        t = threading.Thread(
            target=webhook_worker,
            args=(url, label, message, delay_s, jit, lim, stop_evt, stats, wh_username),
            daemon=True,
        )
        threads.append(t)

    run_spam(stats, threads, labels, [url for url, _ in valid_wh], lim, message)


# ═══════════════════════════════════════════════════════════════
#  CHẾ ĐỘ 2 — USER TOKEN
# ═══════════════════════════════════════════════════════════════

def mode_token(is_bot: bool = False):
    mode_name  = "BOT TOKEN" if is_bot else "USER TOKEN"
    mode_color = "bright_green" if is_bot else "bright_cyan"
    mode_icon  = "🤖" if is_bot else "👤"
    default_f  = "tokens.txt"

    console.print(Panel(
        f"[{mode_color}]{mode_icon} Chế độ {mode_name}[/{mode_color}]\n"
        f"[grey70]Gửi tin qua Discord Channel API.\n"
        f"{'Bot Token dùng prefix Bot trong header Authorization.' if is_bot else 'User Token dùng trực tiếp (nguy cơ ban account).'}\n"
        f"Đọc từ file {default_f} (mỗi dòng 1 token).[/grey70]",
        border_style=mode_color, padding=(0, 2)
    ))

    # Load tokens
    section(f"BƯỚC 1 — Tải {default_f}")
    tok_file   = ask(f"Đường dẫn file {default_f}", default_f)
    raw_tokens = load_lines(tok_file)
    ok_msg(f"Tìm thấy [{mode_color}]{len(raw_tokens)}[/{mode_color}] token trong file")

    # Validate
    console.print(f"[bright_blue]│[/bright_blue] [grey70]Đang xác thực {len(raw_tokens)} token…[/grey70]")
    valid_tokens = []
    for i, tok in enumerate(raw_tokens):
        user  = check_token(tok, is_bot)
        label = f"T{i+1}"
        if user:
            uname = f"{user.get('username','?')}#{user.get('discriminator','0')}"
            label = f"T{i+1}·{user.get('username','?')}"
            ok_msg(f"[{mode_color}]{label}[/{mode_color}] → [white]{uname}[/white]  [grey50](ID: {user.get('id','?')})[/grey50]")
            valid_tokens.append((tok, label))
        else:
            warn_msg(f"Token #{i+1} không hợp lệ — bỏ qua")

    if not valid_tokens:
        err_msg("Không có token hợp lệ!"); sys.exit(1)
    ok_msg(f"[bright_green]{len(valid_tokens)}[/bright_green] / {len(raw_tokens)} token hợp lệ")

    # Channels
    section("BƯỚC 2 — Thêm Channel ID")
    warn_msg("Nhập từng Channel ID. Enter trống để kết thúc.")
    channels = []
    while True:
        ch = ask(f"  Channel ID #{len(channels)+1} (Enter để kết thúc)")
        if not ch:
            if not channels: warn_msg("Cần ít nhất 1 kênh!"); continue
            break
        if not ch.isdigit() or len(ch) < 17:
            warn_msg(f"ID không hợp lệ: {ch}"); continue
        channels.append(ch)
        ok_msg(f"Thêm kênh: [bright_cyan]{ch}[/bright_cyan]")

    # Nội dung + cài đặt
    message              = setup_message()
    delay_s, jit, lim   = setup_settings()

    # Confirm
    console.print()
    cfg = Table(box=box.ROUNDED, border_style=mode_color, show_header=False, padding=(0,2))
    cfg.add_column("", style="grey70"); cfg.add_column("", style="white")
    cfg.add_row(f"{mode_icon} Token hợp lệ", f"[{mode_color}]{len(valid_tokens)}[/{mode_color}]")
    cfg.add_row("📡 Kênh đích",               ", ".join(channels))
    cfg.add_row("💬 Độ dài tin",              f"[bright_cyan]{len(message)}[/bright_cyan] ký tự")
    cfg.add_row("⏱ Delay/Jitter",            f"{delay_s}s ± {jit}s")
    cfg.add_row("🎯 Giới hạn",                f"{lim} tin" if lim > 0 else "[yellow]Vô hạn[/yellow]")
    cfg.add_row("🚀 Luồng",                   f"[bright_green]{len(valid_tokens)} workers song song[/bright_green]")
    console.print(Panel(cfg, title=f"[yellow]📋 Xác Nhận — {mode_name}[/yellow]", border_style="yellow"))

    if not Confirm.ask("\n[yellow]  Bắt đầu spam?[/yellow]", default=True):
        console.print("[grey70]Đã hủy.[/grey70]"); sys.exit(0)

    # Chạy
    stats    = Stats("bot" if is_bot else "user")
    stop_evt = threading.Event()
    threads  = []
    labels   = []

    for tok, label in valid_tokens:
        labels.append(label)
        t = threading.Thread(
            target=token_worker,
            args=(tok, label, channels, message, delay_s, jit, lim, stop_evt, stats, is_bot),
            daemon=True,
        )
        threads.append(t)

    run_spam(stats, threads, labels, channels, lim, message)


# ═══════════════════════════════════════════════════════════════
#  MAIN MENU
# ═══════════════════════════════════════════════════════════════

def main():
    print_banner()

    # Cảnh báo
    console.print(Panel(
        "[yellow]⚠  Sử dụng User Token vi phạm ToS Discord.\n"
        "   Bot Token / Webhook an toàn hơn nhưng vẫn cần tuân thủ API rate limit.\n"
        "   Chỉ dùng cho mục đích học tập / tài khoản test.\n"
        "   Tác giả không chịu trách nhiệm về hậu quả![/yellow]",
        border_style="yellow", title="[yellow]⚠ CẢNH BÁO[/yellow]", padding=(0, 2)
    ))
    console.print()

    # ── MENU CHỌN CHẾ ĐỘ ──────────────────────────────────────
    menu = Table(box=box.ROUNDED, border_style="bright_blue",
                 show_header=False, padding=(0, 3), min_width=52)
    menu.add_column("", style="white", no_wrap=True)
    menu.add_row("[bright_yellow]  [1][/bright_yellow]  🔗  [bold]Webhook[/bold]          [grey50]— Gửi qua Webhook URL[/grey50]")
    menu.add_row("[bright_cyan]  [2][/bright_cyan]  👤  [bold]User Token[/bold]       [grey50]— Gửi bằng tài khoản người dùng[/grey50]")
    menu.add_row("[bright_green]  [3][/bright_green]  🤖  [bold]Bot Token[/bold]        [grey50]— Gửi bằng Discord Bot[/grey50]")
    menu.add_row("[bright_red]  [0][/bright_red]  ❌  [bold]Thoát[/bold]")
    console.print(Panel(menu, title="[bold bright_blue]🚀 CHỌN CHẾ ĐỘ SPAM[/bold bright_blue]",
                        border_style="bright_blue"))

    choice = ask("\nNhập lựa chọn [0/1/2/3]", "1")

    if choice == "1":
        mode_webhook()
    elif choice == "2":
        mode_token(is_bot=False)
    elif choice == "3":
        mode_token(is_bot=True)
    elif choice == "0":
        console.print("[grey70]Thoát.[/grey70]"); sys.exit(0)
    else:
        err_msg(f"Lựa chọn không hợp lệ: {choice}")
        sys.exit(1)


if __name__ == "__main__":
    main()
