from __future__ import annotations

import re
import threading

import customtkinter as ctk

from app.theme import COLORS, FONTS, RADIUS, SPACING, get_font_family
from core.build_info import BuildInfo
from core.feedback import submit_feedback


_RATING_COPY = {
    1: ("Poor", "What went wrong or felt difficult?"),
    2: ("Not good", "What went wrong or felt difficult?"),
    3: ("Okay", "What could SubVela improve?"),
    4: ("Good", "What worked well for you?"),
    5: ("Excellent", "What worked well for you?"),
}


class FeedbackDialog(ctk.CTkToplevel):
    def __init__(
        self,
        parent,
        build_info: BuildInfo,
        trigger: str = "manual",
        on_submitted=None,
        on_later=None,
        on_disable=None,
    ):
        super().__init__(parent)
        self.build_info = build_info
        self.trigger = trigger
        self.on_submitted = on_submitted or (lambda: None)
        self.on_later = on_later or (lambda: None)
        self.on_disable = on_disable or (lambda: None)
        self.rating = 0
        self._finished = False
        self._submitting = False

        self.title("Send feedback to SubVela")
        self.geometry("560x610")
        self.resizable(False, False)
        self.configure(fg_color=COLORS["bg_primary"])
        self.transient(parent)
        self.protocol("WM_DELETE_WINDOW", self._close_later)
        self.bind("<Escape>", lambda _event: self._close_later())
        self.grid_columnconfigure(0, weight=1)

        self._build_ui()
        self.after(20, self._center_on_parent)
        self.after(50, self.grab_set)

    def _build_ui(self):
        ff = get_font_family()
        content = ctk.CTkFrame(
            self,
            fg_color=COLORS["bg_secondary"],
            corner_radius=RADIUS["lg"],
        )
        content.grid(row=0, column=0, sticky="nsew", padx=SPACING["lg"], pady=SPACING["lg"])
        content.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            content,
            text="How was your experience with SubVela?",
            font=ctk.CTkFont(family=ff, size=FONTS["display"][1], weight="bold"),
            text_color=COLORS["text_heading"],
            anchor="w",
        ).grid(row=0, column=0, sticky="ew", padx=SPACING["xl"], pady=(SPACING["xl"], SPACING["xs"]))

        ctk.CTkLabel(
            content,
            text="Your feedback helps guide what gets improved next.",
            font=ctk.CTkFont(family=ff, size=FONTS["body"][1]),
            text_color=COLORS["text_secondary"],
            anchor="w",
        ).grid(row=1, column=0, sticky="ew", padx=SPACING["xl"], pady=(0, SPACING["md"]))

        stars = ctk.CTkFrame(content, fg_color="transparent")
        stars.grid(row=2, column=0, pady=(0, SPACING["xs"]))
        self.star_buttons = []
        for value in range(1, 6):
            button = ctk.CTkButton(
                stars,
                text="☆",
                width=52,
                height=48,
                fg_color="transparent",
                hover_color=COLORS["accent_subtle"],
                text_color=COLORS["text_muted"],
                font=ctk.CTkFont(family="Segoe UI Symbol", size=31),
                corner_radius=RADIUS["md"],
                command=lambda selected=value: self._select_rating(selected),
                cursor="hand2",
            )
            button.grid(row=0, column=value - 1, padx=SPACING["xxs"])
            self.star_buttons.append(button)

        scale_labels = ctk.CTkFrame(content, fg_color="transparent")
        scale_labels.grid(row=3, column=0, pady=(0, SPACING["md"]), padx=SPACING["xl"], sticky="ew")
        scale_labels.grid_columnconfigure(1, weight=1)
        ctk.CTkLabel(
            scale_labels, text="Poor", font=ctk.CTkFont(family=ff, size=FONTS["caption"][1]),
            text_color=COLORS["text_secondary"],
        ).grid(row=0, column=0, sticky="w")
        self.rating_label = ctk.CTkLabel(
            scale_labels, text="Choose a rating", font=ctk.CTkFont(family=ff, size=FONTS["small"][1], weight="bold"),
            text_color=COLORS["text_secondary"],
        )
        self.rating_label.grid(row=0, column=1)
        ctk.CTkLabel(
            scale_labels, text="Excellent", font=ctk.CTkFont(family=ff, size=FONTS["caption"][1]),
            text_color=COLORS["text_secondary"],
        ).grid(row=0, column=2, sticky="e")

        self.note_box = ctk.CTkTextbox(
            content,
            height=105,
            fg_color=COLORS["entry_bg"],
            border_color=COLORS["entry_border"],
            border_width=1,
            text_color=COLORS["text_primary"],
            font=ctk.CTkFont(family=ff, size=FONTS["body"][1]),
            corner_radius=RADIUS["md"],
            wrap="word",
        )
        self.note_box.grid(row=4, column=0, sticky="ew", padx=SPACING["xl"], pady=(0, SPACING["md"]))
        self._note_placeholder = "Tell us about your experience."
        self._note_has_placeholder = True
        self.note_box.insert("1.0", self._note_placeholder)
        self.note_box.configure(text_color=COLORS["text_secondary"])
        self.note_box.bind("<FocusIn>", self._clear_note_placeholder)
        self.note_box.bind("<FocusOut>", self._restore_note_placeholder)

        ctk.CTkLabel(
            content,
            text="Email address (optional)",
            font=ctk.CTkFont(family=ff, size=FONTS["small_bold"][1], weight="bold"),
            text_color=COLORS["text_primary"],
            anchor="w",
        ).grid(row=5, column=0, sticky="ew", padx=SPACING["xl"], pady=(0, SPACING["xs"]))

        self.email_entry = ctk.CTkEntry(
            content,
            height=36,
            fg_color=COLORS["entry_bg"],
            border_color=COLORS["entry_border"],
            text_color=COLORS["text_primary"],
            placeholder_text="you@example.com",
            font=ctk.CTkFont(family=ff, size=FONTS["body"][1]),
            corner_radius=RADIUS["md"],
        )
        self.email_entry.grid(row=6, column=0, sticky="ew", padx=SPACING["xl"], pady=(0, SPACING["xs"]))

        ctk.CTkLabel(
            content,
            text="Anonymous by default. Email is only used to follow up about this feedback. No videos, subtitles, filenames, or API keys are attached.",
            font=ctk.CTkFont(family=ff, size=FONTS["caption"][1]),
            text_color=COLORS["text_secondary"],
            anchor="w",
            justify="left",
            wraplength=450,
        ).grid(row=7, column=0, sticky="ew", padx=SPACING["xl"], pady=(0, SPACING["sm"]))

        self.dont_ask_var = ctk.BooleanVar(value=False)
        if self.trigger != "manual":
            self.dont_ask_checkbox = ctk.CTkCheckBox(
                content,
                text="Don't ask again automatically",
                variable=self.dont_ask_var,
                font=ctk.CTkFont(family=ff, size=FONTS["small"][1]),
                text_color=COLORS["text_secondary"],
                fg_color=COLORS["accent"],
                hover_color=COLORS["accent_hover"],
                checkmark_color=COLORS["button_text"],
                corner_radius=RADIUS["xs"],
            )
            self.dont_ask_checkbox.grid(
                row=8,
                column=0,
                sticky="w",
                padx=SPACING["xl"],
                pady=(0, SPACING["sm"]),
            )

        self.status_label = ctk.CTkLabel(
            content,
            text="",
            height=18,
            font=ctk.CTkFont(family=ff, size=FONTS["small"][1]),
            text_color=COLORS["error"],
        )
        self.status_label.grid(row=9, column=0, sticky="ew", padx=SPACING["xl"])

        actions = ctk.CTkFrame(content, fg_color="transparent")
        actions.grid(row=10, column=0, sticky="ew", padx=SPACING["xl"], pady=(SPACING["xs"], SPACING["xl"]))
        actions.grid_columnconfigure(0, weight=1)

        later_text = "Maybe later" if self.trigger != "manual" else "Cancel"
        self.later_button = ctk.CTkButton(
            actions,
            text=later_text,
            width=110,
            height=38,
            fg_color=COLORS["button_secondary"],
            hover_color=COLORS["button_secondary_hover"],
            text_color=COLORS["button_text_secondary"],
            font=ctk.CTkFont(family=ff, size=FONTS["body_bold"][1], weight="bold"),
            corner_radius=RADIUS["md"],
            command=self._close_later,
        )
        self.later_button.grid(row=0, column=1, padx=(0, SPACING["sm"]))

        self.send_button = ctk.CTkButton(
            actions,
            text="Send feedback",
            width=136,
            height=38,
            state="disabled",
            fg_color=COLORS["button_primary"],
            hover_color=COLORS["button_primary_hover"],
            text_color=COLORS["button_text"],
            font=ctk.CTkFont(family=ff, size=FONTS["body_bold"][1], weight="bold"),
            corner_radius=RADIUS["md"],
            command=self._submit,
        )
        self.send_button.grid(row=0, column=2)

    def _select_rating(self, rating: int):
        self.rating = rating
        label, _prompt = _RATING_COPY[rating]
        self.rating_label.configure(text=f"{rating} of 5 · {label}", text_color=COLORS["accent"])
        for index, button in enumerate(self.star_buttons, start=1):
            selected = index <= rating
            button.configure(
                text="★" if selected else "☆",
                text_color=COLORS["accent"] if selected else COLORS["text_muted"],
            )
        self.send_button.configure(state="normal")
        self.status_label.configure(text="")

    def _submit(self):
        if self._submitting or not self.rating:
            return
        email = self.email_entry.get().strip()
        if email and not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email):
            self.status_label.configure(text="Enter a valid email address or leave it blank.")
            return

        self._submitting = True
        self.send_button.configure(state="disabled", text="Sending...")
        self.later_button.configure(state="disabled")
        message = "" if self._note_has_placeholder else self.note_box.get("1.0", "end").strip()

        def worker():
            try:
                submit_feedback(
                    self.build_info,
                    rating=self.rating,
                    message=message,
                    email=email,
                    trigger=self.trigger,
                )
            except Exception as exc:
                self.after(0, lambda: self._finish_submit(str(exc)))
            else:
                self.after(0, lambda: self._finish_submit(None))

        threading.Thread(target=worker, daemon=True).start()

    def _clear_note_placeholder(self, _event=None):
        if not self._note_has_placeholder:
            return
        self.note_box.delete("1.0", "end")
        self.note_box.configure(text_color=COLORS["text_primary"])
        self._note_has_placeholder = False

    def _restore_note_placeholder(self, _event=None):
        if self.note_box.get("1.0", "end").strip():
            return
        self.note_box.insert("1.0", self._note_placeholder)
        self.note_box.configure(text_color=COLORS["text_secondary"])
        self._note_has_placeholder = True

    def _finish_submit(self, error_message: str | None):
        self._submitting = False
        if error_message:
            self.status_label.configure(text=error_message, text_color=COLORS["error"])
            self.send_button.configure(state="normal", text="Try again")
            self.later_button.configure(state="normal")
            return

        self._finished = True
        self.status_label.configure(text="Thanks for helping improve SubVela.", text_color=COLORS["success"])
        self.send_button.configure(text="Sent", state="disabled")
        if self.trigger != "manual" and self.dont_ask_var.get():
            self.on_disable()
        self.on_submitted()
        self.after(1100, self.destroy)

    def _close_later(self):
        if self._submitting:
            return
        if not self._finished and self.trigger != "manual":
            if self.dont_ask_var.get():
                self.on_disable()
            else:
                self.on_later()
        self.destroy()

    def _center_on_parent(self):
        self.update_idletasks()
        parent = self.master
        x = parent.winfo_rootx() + max(0, (parent.winfo_width() - self.winfo_width()) // 2)
        y = parent.winfo_rooty() + max(0, (parent.winfo_height() - self.winfo_height()) // 2)
        self.geometry(f"+{x}+{y}")
