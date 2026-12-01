import ctypes
import datetime
import threading
import time
import tkinter as tk
import customtkinter as ctk

# Ensure sharp DPI rendering on Windows 10/11 high-DPI monitors
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(1)
except Exception:
    pass

# --- Windows Mouse & Power APIs ---
MOUSEEVENTF_LEFTDOWN = 0x0002
MOUSEEVENTF_LEFTUP = 0x0004
MOUSEEVENTF_RIGHTDOWN = 0x0008
MOUSEEVENTF_RIGHTUP = 0x0010
MOUSEEVENTF_MIDDLEDOWN = 0x0020
MOUSEEVENTF_MIDDLEUP = 0x0040

ES_CONTINUOUS = 0x80000000
ES_SYSTEM_REQUIRED = 0x00000001
ES_DISPLAY_REQUIRED = 0x00000002


class POINT(ctypes.Structure):
    _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]


def get_cursor_pos():
    pt = POINT()
    ctypes.windll.user32.GetCursorPos(ctypes.byref(pt))
    return pt.x, pt.y


def perform_click(x, y, button="Left", move_cursor=True, double_click=False):
    if move_cursor:
        ctypes.windll.user32.SetCursorPos(int(x), int(y))
        time.sleep(0.025)

    down_flag, up_flag = {
        "Left": (MOUSEEVENTF_LEFTDOWN, MOUSEEVENTF_LEFTUP),
        "Right": (MOUSEEVENTF_RIGHTDOWN, MOUSEEVENTF_RIGHTUP),
        "Middle": (MOUSEEVENTF_MIDDLEDOWN, MOUSEEVENTF_MIDDLEUP),
    }[button]

    repeats = 2 if double_click else 1
    for i in range(repeats):
        ctypes.windll.user32.mouse_event(down_flag, 0, 0, 0, 0)
        ctypes.windll.user32.mouse_event(up_flag, 0, 0, 0, 0)
        if i == 0 and double_click:
            time.sleep(0.05)


def set_prevent_sleep(enable: bool):
    if enable:
        ctypes.windll.kernel32.SetThreadExecutionState(
            ES_CONTINUOUS | ES_SYSTEM_REQUIRED | ES_DISPLAY_REQUIRED
        )
    else:
        ctypes.windll.kernel32.SetThreadExecutionState(ES_CONTINUOUS)


# --- Sphere UI Design Tokens ---
TOKENS = {
    "canvas": "#F6F7FB",
    "card": "#FFFFFF",
    "border": "#E5E7EB",
    "primary": "#3563E9",
    "primary_hover": "#264EC7",
    "primary_tint": "#EBF0FF",
    "charcoal": "#14151F",
    "charcoal_hover": "#252736",
    "text_primary": "#14151F",
    "text_secondary": "#6B7280",
    "input_bg": "#F9FAFB",
    "success_bg": "#ECFDF5",
    "success_fg": "#065F46",
    "warn_bg": "#FFFBEB",
    "warn_fg": "#92400E",
    "danger": "#DC2626",
    "danger_hover": "#B91C1C",
}


class SphereCard(ctk.CTkFrame):
    """Elevated 16px rounded card with 1px light border."""

    def __init__(self, master, **kwargs):
        super().__init__(
            master,
            fg_color=TOKENS["card"],
            border_color=TOKENS["border"],
            border_width=1,
            corner_radius=16,
            **kwargs,
        )


class SphereMouseClickerApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        ctk.set_appearance_mode("light")
        self.title("PulseClick — Scheduled Precision Automation")
        self.geometry("760x640")
        self.minsize(680, 600)
        self.configure(fg_color=TOKENS["canvas"])

        # State
        self.armed = False
        self.capturing = False
        self.target_dt = None
        self.history_logs = []

        # Typography (Segoe UI Variable / Segoe UI with tabular figures)
        self.font_title = ctk.CTkFont(family="Segoe UI", size=20, weight="bold")
        self.font_hero = ctk.CTkFont(family="Consolas", size=34, weight="bold")
        self.font_countdown = ctk.CTkFont(family="Consolas", size=16, weight="bold")
        self.font_card_title = ctk.CTkFont(family="Segoe UI", size=15, weight="bold")
        self.font_body = ctk.CTkFont(family="Segoe UI", size=14, weight="normal")
        self.font_body_bold = ctk.CTkFont(family="Segoe UI", size=14, weight="bold")
        self.font_caption = ctk.CTkFont(family="Segoe UI", size=12, weight="normal")
        self.font_badge = ctk.CTkFont(family="Segoe UI", size=12, weight="bold")

        self._build_top_bar()
        self._build_workspace()
        self._tick_clock()

        self.protocol("WM_DELETE_WINDOW", self._on_close)

    def _build_top_bar(self):
        header = ctk.CTkFrame(
            self,
            fg_color=TOKENS["card"],
            border_color=TOKENS["border"],
            border_width=1,
            corner_radius=0,
            height=64,
        )
        header.pack(fill="x", side="top")
        header.pack_propagate(False)

        inner = ctk.CTkFrame(header, fg_color="transparent")
        inner.pack(fill="both", expand=True, padx=24)

        # Left Brand Identity
        brand_wrap = ctk.CTkFrame(inner, fg_color="transparent")
        brand_wrap.pack(side="left", pady=12)

        logo_pill = ctk.CTkFrame(
            brand_wrap,
            fg_color=TOKENS["primary"],
            width=32,
            height=32,
            corner_radius=10,
        )
        logo_pill.pack(side="left", padx=(0, 10))
        logo_pill.pack_propagate(False)
        ctk.CTkLabel(
            logo_pill, text="⌖", text_color="#FFFFFF", font=("Segoe UI", 16, "bold")
        ).place(relx=0.5, rely=0.5, anchor="center")

        ctk.CTkLabel(
            brand_wrap,
            text="PulseClick",
            font=self.font_title,
            text_color=TOKENS["text_primary"],
        ).pack(side="left")

        ctk.CTkLabel(
            brand_wrap,
            text="  /  Precision Trigger",
            font=self.font_body,
            text_color=TOKENS["text_secondary"],
        ).pack(side="left")

        # Right Status Pill (Icon + Text + Color)
        self.status_pill = ctk.CTkFrame(
            inner,
            fg_color=TOKENS["primary_tint"],
            corner_radius=999,
            height=34,
        )
        self.status_pill.pack(side="right", pady=15)

        self.status_label = ctk.CTkLabel(
            self.status_pill,
            text="●  IDLE — READY",
            font=self.font_badge,
            text_color=TOKENS["primary"],
            padx=14,
            pady=4,
        )
        self.status_label.pack()

    def _build_workspace(self):
        main = ctk.CTkFrame(self, fg_color="transparent")
        main.pack(fill="both", expand=True, padx=24, pady=20)
        main.grid_columnconfigure(0, weight=1, uniform="col")
        main.grid_columnconfigure(1, weight=1, uniform="col")

        # --- ROW 0: Hero Clock & Schedule Card (Full Width) ---
        hero_card = SphereCard(main)
        hero_card.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 16))

        hero_inner = ctk.CTkFrame(hero_card, fg_color="transparent")
        hero_inner.pack(fill="x", padx=24, pady=20)

        # Left: System Clock KPI
        clock_col = ctk.CTkFrame(hero_inner, fg_color="transparent")
        clock_col.pack(side="left")

        ctk.CTkLabel(
            clock_col,
            text="LOCAL SYSTEM TIME",
            font=self.font_caption,
            text_color=TOKENS["text_secondary"],
        ).pack(anchor="w")

        self.live_clock_label = ctk.CTkLabel(
            clock_col,
            text="00:00:00",
            font=self.font_hero,
            text_color=TOKENS["text_primary"],
        )
        self.live_clock_label.pack(anchor="w", pady=(2, 0))

        self.countdown_label = ctk.CTkLabel(
            clock_col,
            text="⏱  No active schedule",
            font=self.font_caption,
            text_color=TOKENS["text_secondary"],
        )
        self.countdown_label.pack(anchor="w", pady=(4, 0))

        # Right: Target Time Input + Quick Offset Chips (44px tap targets)
        target_col = ctk.CTkFrame(hero_inner, fg_color="transparent")
        target_col.pack(side="right")

        ctk.CTkLabel(
            target_col,
            text="TARGET EXECUTION TIME (HH:MM:SS)",
            font=self.font_caption,
            text_color=TOKENS["text_secondary"],
        ).pack(anchor="e")

        input_row = ctk.CTkFrame(target_col, fg_color="transparent")
        input_row.pack(anchor="e", pady=(6, 8))

        default_time = (
            datetime.datetime.now() + datetime.timedelta(minutes=1)
        ).strftime("%H:%M:%S")
        self.time_var = tk.StringVar(value=default_time)

        self.time_entry = ctk.CTkEntry(
            input_row,
            textvariable=self.time_var,
            width=150,
            height=44,
            corner_radius=10,
            fg_color=TOKENS["input_bg"],
            border_color=TOKENS["border"],
            border_width=1,
            text_color=TOKENS["text_primary"],
            font=("Consolas", 18, "bold"),
            justify="center",
        )
        self.time_entry.pack(side="left")

        # Quick offset pills (+10s, +1m, +5m)
        chips_row = ctk.CTkFrame(target_col, fg_color="transparent")
        chips_row.pack(anchor="e")

        for label, secs in [("+15s", 15), ("+1m", 60), ("+5m", 300)]:
            chip = ctk.CTkButton(
                chips_row,
                text=label,
                width=58,
                height=36,
                corner_radius=999,
                fg_color=TOKENS["primary_tint"],
                hover_color="#DCE5FF",
                text_color=TOKENS["primary"],
                font=self.font_badge,
                command=lambda s=secs: self._set_relative_time(s),
            )
            chip.pack(side="left", padx=(8, 0))

        # --- ROW 1, COL 0: Target Coordinates Card ---
        coord_card = SphereCard(main)
        coord_card.grid(row=1, column=0, sticky="nsew", padx=(0, 8), pady=(0, 16))

        c_pad = ctk.CTkFrame(coord_card, fg_color="transparent")
        c_pad.pack(fill="both", expand=True, padx=22, pady=20)

        ctk.CTkLabel(
            c_pad,
            text="Cursor Position",
            font=self.font_card_title,
            text_color=TOKENS["text_primary"],
        ).pack(anchor="w")

        ctk.CTkLabel(
            c_pad,
            text="Choose live cursor or fixed screen coordinates",
            font=self.font_caption,
            text_color=TOKENS["text_secondary"],
        ).pack(anchor="w", pady=(2, 14))

        self.use_live_cursor = tk.BooleanVar(value=True)
        self.live_switch = ctk.CTkSwitch(
            c_pad,
            text="Click at live cursor position",
            variable=self.use_live_cursor,
            font=self.font_body,
            text_color=TOKENS["text_primary"],
            progress_color=TOKENS["primary"],
            height=44,
            command=self._toggle_coord_inputs,
        )
        self.live_switch.pack(anchor="w", pady=(0, 12))

        xy_row = ctk.CTkFrame(c_pad, fg_color="transparent")
        xy_row.pack(fill="x", pady=(0, 14))

        self.x_var = tk.StringVar(value="960")
        self.y_var = tk.StringVar(value="540")

        ctk.CTkLabel(xy_row, text="X", font=self.font_body_bold, text_color=TOKENS["text_secondary"]).pack(side="left", padx=(0, 6))
        self.x_entry = ctk.CTkEntry(
            xy_row,
            textvariable=self.x_var,
            width=82,
            height=44,
            corner_radius=10,
            fg_color=TOKENS["input_bg"],
            border_color=TOKENS["border"],
            font=self.font_body_bold,
            justify="center",
            state="disabled",
        )
        self.x_entry.pack(side="left", padx=(0, 14))

        ctk.CTkLabel(xy_row, text="Y", font=self.font_body_bold, text_color=TOKENS["text_secondary"]).pack(side="left", padx=(0, 6))
        self.y_entry = ctk.CTkEntry(
            xy_row,
            textvariable=self.y_var,
            width=82,
            height=44,
            corner_radius=10,
            fg_color=TOKENS["input_bg"],
            border_color=TOKENS["border"],
            font=self.font_body_bold,
            justify="center",
            state="disabled",
        )
        self.y_entry.pack(side="left")

        self.capture_btn = ctk.CTkButton(
            c_pad,
            text="⌖  Capture Spot (3s Delay)",
            height=44,
            corner_radius=10,
            fg_color=TOKENS["charcoal"],
            hover_color=TOKENS["charcoal_hover"],
            text_color="#FFFFFF",
            font=self.font_body_bold,
            state="disabled",
            command=self._start_capture,
        )
        self.capture_btn.pack(fill="x")

        # --- ROW 1, COL 1: Click Behavior Card ---
        action_card = SphereCard(main)
        action_card.grid(row=1, column=1, sticky="nsew", padx=(8, 0), pady=(0, 16))

        a_pad = ctk.CTkFrame(action_card, fg_color="transparent")
        a_pad.pack(fill="both", expand=True, padx=22, pady=20)

        ctk.CTkLabel(
            a_pad,
            text="Click Behavior",
            font=self.font_card_title,
            text_color=TOKENS["text_primary"],
        ).pack(anchor="w")

        ctk.CTkLabel(
            a_pad,
            text="Configure mouse button, cadence, and power state",
            font=self.font_caption,
            text_color=TOKENS["text_secondary"],
        ).pack(anchor="w", pady=(2, 14))

        self.button_seg = ctk.CTkSegmentedButton(
            a_pad,
            values=["Left", "Right", "Middle"],
            height=44,
            corner_radius=10,
            fg_color=TOKENS["canvas"],
            selected_color=TOKENS["primary"],
            selected_hover_color=TOKENS["primary_hover"],
            unselected_color=TOKENS["canvas"],
            unselected_hover_color="#E5E7EB",
            text_color=TOKENS["text_primary"],
            font=self.font_body_bold,
        )
        self.button_seg.set("Left")
        self.button_seg.pack(fill="x", pady=(0, 12))

        self.double_click_var = tk.BooleanVar(value=False)
        ctk.CTkCheckBox(
            a_pad,
            text="Send double-click",
            variable=self.double_click_var,
            font=self.font_body,
            text_color=TOKENS["text_primary"],
            fg_color=TOKENS["primary"],
            hover_color=TOKENS["primary_hover"],
            checkbox_width=22,
            checkbox_height=22,
            height=44,
        ).pack(anchor="w", pady=(0, 4))

        self.keep_awake_var = tk.BooleanVar(value=True)
        ctk.CTkCheckBox(
            a_pad,
            text="Prevent Windows sleep while armed",
            variable=self.keep_awake_var,
            font=self.font_body,
            text_color=TOKENS["text_primary"],
            fg_color=TOKENS["primary"],
            hover_color=TOKENS["primary_hover"],
            checkbox_width=22,
            checkbox_height=22,
            height=44,
        ).pack(anchor="w")

        # --- ROW 2: Primary Action Bar + Execution Log Card ---
        footer_card = SphereCard(main)
        footer_card.grid(row=2, column=0, columnspan=2, sticky="ew")

        f_pad = ctk.CTkFrame(footer_card, fg_color="transparent")
        f_pad.pack(fill="x", padx=24, pady=20)

        btn_row = ctk.CTkFrame(f_pad, fg_color="transparent")
        btn_row.pack(fill="x")

        self.arm_btn = ctk.CTkButton(
            btn_row,
            text="▶  Arm Scheduled Click",
            height=48,
            corner_radius=12,
            fg_color=TOKENS["primary"],
            hover_color=TOKENS["primary_hover"],
            text_color="#FFFFFF",
            font=self.font_body_bold,
            command=self._arm_schedule,
        )
        self.arm_btn.pack(side="left", fill="x", expand=True, padx=(0, 12))

        self.cancel_btn = ctk.CTkButton(
            btn_row,
            text="✕  Cancel",
            width=140,
            height=48,
            corner_radius=12,
            fg_color=TOKENS["canvas"],
            hover_color="#E5E7EB",
            border_color=TOKENS["border"],
            border_width=1,
            text_color=TOKENS["text_primary"],
            font=self.font_body_bold,
            state="disabled",
            command=self._cancel_schedule,
        )
        self.cancel_btn.pack(side="right")

        self.log_label = ctk.CTkLabel(
            f_pad,
            text="Last event: Ready for scheduling.",
            font=self.font_caption,
            text_color=TOKENS["text_secondary"],
        )
        self.log_label.pack(anchor="w", pady=(12, 0))

    # --- UI Helpers & Logic ---
    def _set_status(self, text, bg, fg):
        self.status_pill.configure(fg_color=bg)
        self.status_label.configure(text=text, text_color=fg)

    def _set_relative_time(self, seconds_ahead):
        future = datetime.datetime.now() + datetime.timedelta(seconds=seconds_ahead)
        self.time_var.set(future.strftime("%H:%M:%S"))

    def _toggle_coord_inputs(self):
        state = "disabled" if self.use_live_cursor.get() else "normal"
        self.x_entry.configure(state=state)
        self.y_entry.configure(state=state)
        self.capture_btn.configure(state=state)

    def _start_capture(self):
        if self.capturing:
            return
        self.capturing = True
        self.capture_btn.configure(text="⏳  Move cursor to target (3s)...", state="disabled")
        self._set_status("●  CAPTURING COORDINATES", TOKENS["warn_bg"], TOKENS["warn_fg"])
        self.after(3000, self._finish_capture)

    def _finish_capture(self):
        x, y = get_cursor_pos()
        self.x_var.set(str(x))
        self.y_var.set(str(y))
        self.capturing = False
        self.capture_btn.configure(text="⌖  Capture Spot (3s Delay)", state="normal")
        self._set_status("●  IDLE — READY", TOKENS["primary_tint"], TOKENS["primary"])
        self.log_label.configure(text=f"Last event: Captured screen coordinates ({x}, {y}).")

    def _tick_clock(self):
        now = datetime.datetime.now()
        self.live_clock_label.configure(text=now.strftime("%H:%M:%S"))

        if self.armed and self.target_dt:
            delta = (self.target_dt - now).total_seconds()
            if delta > 0:
                mins, secs = divmod(int(delta), 60)
                hrs, mins = divmod(mins, 60)
                ms = int((delta - int(delta)) * 10)
                self.countdown_label.configure(
                    text=f"⏱  Fires in {hrs:02d}:{mins:02d}:{secs:02d}.{ms}  ({self.target_dt.strftime('%H:%M:%S')})",
                    text_color=TOKENS["primary"],
                )
        self.after(100, self._tick_clock)

    def _arm_schedule(self):
        raw = self.time_var.get().strip()
        try:
            parsed_time = datetime.datetime.strptime(raw, "%H:%M:%S").time()
        except ValueError:
            self._set_status("▲  INVALID TIME FORMAT", TOKENS["warn_bg"], TOKENS["warn_fg"])
            self.log_label.configure(text="Error: Enter time strictly as HH:MM:SS (e.g., 14:30:00).")
            return

        if not self.use_live_cursor.get():
            try:
                int(self.x_var.get())
                int(self.y_var.get())
            except ValueError:
                self._set_status("▲  INVALID COORDINATES", TOKENS["warn_bg"], TOKENS["warn_fg"])
                self.log_label.configure(text="Error: X and Y coordinates must be whole integers.")
                return

        now = datetime.datetime.now()
        target = datetime.datetime.combine(now.date(), parsed_time)
        if target <= now:
            target += datetime.timedelta(days=1)

        self.target_dt = target
        self.armed = True

        if self.keep_awake_var.get():
            set_prevent_sleep(True)

        self.arm_btn.configure(state="disabled")
        self.time_entry.configure(state="disabled")
        self.cancel_btn.configure(state="normal")
        self._set_status(f"●  ARMED FOR {target.strftime('%H:%M:%S')}", TOKENS["warn_bg"], TOKENS["warn_fg"])
        self.log_label.configure(text=f"Scheduled: {self.button_seg.get()} click queued for {target.strftime('%Y-%m-%d %H:%M:%S')}.")

        threading.Thread(target=self._worker_wait, args=(target,), daemon=True).start()

    def _worker_wait(self, target_dt):
        while self.armed:
            remaining = (target_dt - datetime.datetime.now()).total_seconds()
            if remaining <= 0:
                break
            time.sleep(min(0.02, remaining))

        if self.armed:
            move = not self.use_live_cursor.get()
            x = int(self.x_var.get()) if move else 0
            y = int(self.y_var.get()) if move else 0
            btn = self.button_seg.get()
            dbl = self.double_click_var.get()

            perform_click(x, y, button=btn, move_cursor=move, double_click=dbl)
            fired_at = datetime.datetime.now().strftime("%H:%M:%S.%f")[:-3]
            self.after(0, lambda: self._on_executed(fired_at, btn, move, x, y))

    def _on_executed(self, fired_at, btn, moved, x, y):
        self.armed = False
        self.target_dt = None
        set_prevent_sleep(False)

        self.arm_btn.configure(state="normal")
        self.time_entry.configure(state="normal")
        self.cancel_btn.configure(state="disabled")
        self.countdown_label.configure(text="✓  Completed", text_color=TOKENS["success_fg"])
        self._set_status("✓  EXECUTED", TOKENS["success_bg"], TOKENS["success_fg"])

        loc = f"at ({x}, {y})" if moved else "at live cursor"
        self.log_label.configure(text=f"Executed: {btn} click {loc} at {fired_at}.")

    def _cancel_schedule(self):
        self.armed = False
        self.target_dt = None
        set_prevent_sleep(False)

        self.arm_btn.configure(state="normal")
        self.time_entry.configure(state="normal")
        self.cancel_btn.configure(state="disabled")
        self.countdown_label.configure(text="⏱  Schedule cancelled", text_color=TOKENS["text_secondary"])
        self._set_status("●  IDLE — READY", TOKENS["primary_tint"], TOKENS["primary"])
        self.log_label.configure(text="Last event: Scheduled click cancelled by user.")

    def _on_close(self):
        self.armed = False
        set_prevent_sleep(False)
        self.destroy()


if __name__ == "__main__":
    app = SphereMouseClickerApp()
    app.mainloop()