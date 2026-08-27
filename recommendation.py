"""
recommender_gui.py
-------------------
SMART RECOMMENDER AGENT - Interactive GUI Edition

A step-by-step, customer-friendly recommender app built with CustomTkinter.
It works exactly like the "math behind Netflix" idea from the lab guide:
every item is a vector of numbers, and cosine similarity finds the closest
matches - but wrapped in a simple guided flow so nobody gets confused:

    Step 1: Welcome screen
    Step 2: Pick a category (Movies / Sports / Kids / Adult)
    Step 3: Pick something you already like from that category
    Step 4: See your personalised top recommendations, with a reason why

Theme: soft sky blue + light pink, with a gentle glow effect on buttons
and cards for a friendly, modern feel.

Run with:
    python recommender_gui.py

Install dependency first (only once per computer):
    pip install customtkinter numpy
"""

import numpy as np
import customtkinter as ctk

# ============================================================
# SECTION 1: COLOUR THEME - Sky Blue + Light Pink
# ============================================================

ctk.set_appearance_mode("light")
ctk.set_default_color_theme("blue")

BG = "#EAF6FF"            # soft sky-blue page background
CARD_BG = "#FFFFFF"       # white card surface
SKY = "#4FC3F7"           # primary sky blue accent
SKY_DARK = "#0288D1"      # deeper blue for buttons/headings
PINK = "#F8BBD0"          # primary light pink accent
PINK_DARK = "#F48FB1"     # deeper pink for buttons/highlights
TEXT_DARK = "#20313F"
TEXT_MUTED = "#6B7C93"
GLOW_RING = "#BEEBFF"     # very light blue glow ring around cards

FONT_FAMILY = "Segoe UI"


def make_font(size, weight="normal"):
    return ctk.CTkFont(family=FONT_FAMILY, size=size, weight=weight)


def _hex_to_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def _rgb_to_hex(rgb):
    return "#{:02x}{:02x}{:02x}".format(*[max(0, min(255, int(c))) for c in rgb])


def blend(color_a, color_b, t):
    """Blend two hex colors together. t=0 -> color_a, t=1 -> color_b."""
    a, b = _hex_to_rgb(color_a), _hex_to_rgb(color_b)
    mixed = tuple(a[i] + (b[i] - a[i]) * t for i in range(3))
    return _rgb_to_hex(mixed)


# ============================================================
# SECTION 2: THE RECOMMENDATION ENGINE (vectors + cosine similarity)
# ============================================================
# Each category has its own list of "features" (what each number in the
# vector means) and a library of items rated 0-10 on those features.
# This mirrors exactly what the lab guide teaches: turn items into
# vectors, then use cosine similarity to find the closest matches.

CATEGORIES = {
    "Movies": {
        "icon": "🎬",
        "features": ["Action", "Romance", "Comedy", "Thriller"],
        "items": {
            "Die Hard": [9, 1, 2, 7],
            "The Notebook": [1, 9, 3, 2],
            "Deadpool": [8, 2, 8, 4],
            "Toy Story": [3, 2, 7, 1],
            "Inception": [7, 1, 2, 9],
            "Titanic": [3, 9, 1, 4],
            "The Hangover": [2, 1, 10, 1],
            "John Wick": [10, 1, 1, 6],
        },
    },
    "Sports": {
        "icon": "🏅",
        "features": ["Team Play", "Speed", "Strategy", "Physicality"],
        "items": {
            "Basketball": [8, 8, 6, 7],
            "Soccer": [9, 7, 6, 7],
            "Tennis": [2, 7, 7, 6],
            "Chess": [1, 1, 10, 1],
            "Boxing": [1, 5, 6, 10],
            "Swimming": [1, 8, 3, 8],
            "Cricket": [8, 4, 8, 4],
            "Formula 1": [3, 10, 8, 5],
        },
    },
    "Kids": {
        "icon": "🧸",
        "features": ["Adventure", "Education", "Fantasy", "Comedy"],
        "items": {
            "Paw Patrol": [8, 6, 3, 6],
            "Peppa Pig": [3, 7, 4, 8],
            "Bluey": [6, 7, 5, 8],
            "Frozen": [7, 3, 9, 4],
            "My Little Pony": [4, 4, 9, 5],
            "Sesame Street": [2, 10, 3, 6],
            "Pokemon": [8, 3, 8, 4],
            "Curious George": [6, 8, 3, 7],
        },
    },
    "Adult": {
        "icon": "🎭",
        "features": ["Drama Intensity", "Realism", "Suspense", "Romance"],
        "items": {
            "Breaking Bad": [9, 9, 9, 2],
            "The Godfather": [8, 8, 7, 3],
            "Game of Thrones": [8, 6, 9, 5],
            "The Crown": [6, 8, 3, 4],
            "Better Call Saul": [7, 9, 7, 2],
            "Ozark": [8, 8, 8, 3],
            "Peaky Blinders": [8, 7, 8, 4],
            "Money Heist": [7, 5, 9, 4],
        },
    },
}


def cosine_similarity(a, b):
    """The fair similarity score from Week 4: dot product / (length * length)."""
    a, b = np.array(a, dtype=float), np.array(b, dtype=float)
    denom = np.linalg.norm(a) * np.linalg.norm(b)
    if denom == 0:
        return 0.0
    return float(np.dot(a, b) / denom)


def get_recommendations(category_name, chosen_item, top_n):
    """
    Return the top_n most similar items to chosen_item within its category,
    as a list of (title, similarity_0_to_1, reason_feature_name).
    """
    cat = CATEGORIES[category_name]
    features = cat["features"]
    items = cat["items"]
    chosen_vec = np.array(items[chosen_item], dtype=float)

    results = []
    for title, vec in items.items():
        if title == chosen_item:
            continue
        vec = np.array(vec, dtype=float)
        score = cosine_similarity(chosen_vec, vec)
        # The "reason": the feature where both items score highest together.
        shared_strength = chosen_vec * vec
        reason_feature = features[int(np.argmax(shared_strength))]
        results.append((title, score, reason_feature))

    results.sort(key=lambda pair: pair[1], reverse=True)
    return results[:top_n]


# ============================================================
# SECTION 3: REUSABLE LIGHT-THEME WIDGETS
# ============================================================

class SoftCard(ctk.CTkFrame):
    """A card with a soft pastel glow ring around it (sky blue by default)."""

    def __init__(self, parent, glow_color=GLOW_RING, corner_radius=18, **kwargs):
        super().__init__(parent, fg_color=blend(BG, glow_color, 0.9),
                          corner_radius=corner_radius, **kwargs)
        self.inner = ctk.CTkFrame(self, fg_color=CARD_BG,
                                   corner_radius=max(corner_radius - 6, 4))
        self.inner.pack(fill="both", expand=True, padx=4, pady=4)


class PulseButton(ctk.CTkButton):
    """A button with a gentle breathing glow, used for the main call-to-action."""

    def __init__(self, parent, text, command=None, base_color=SKY_DARK,
                 hover_color=SKY, text_color="#FFFFFF", height=52, **kwargs):
        super().__init__(parent, text=text, command=command, fg_color=base_color,
                          hover_color=hover_color, text_color=text_color,
                          height=height, corner_radius=16,
                          font=make_font(16, "bold"), **kwargs)
        self._base_color = base_color
        self._t = 0.0
        self._direction = 1
        self._job = None

    def start_pulse(self):
        if self._job is not None:
            return
        light = blend(self._base_color, "#FFFFFF", 0.35)

        def tick():
            self._t += self._direction * 0.05
            if self._t >= 1:
                self._t, self._direction = 1, -1
            elif self._t <= 0:
                self._t, self._direction = 0, 1
            try:
                self.configure(fg_color=blend(self._base_color, light, self._t))
            except Exception:
                return
            self._job = self.after(60, tick)

        tick()


# ============================================================
# SECTION 4: MAIN APPLICATION
# ============================================================

class RecommenderApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Smart Recommender")
        self.geometry("1000x680")
        self.minsize(820, 560)
        self.configure(fg_color=BG)

        # ---- Wizard state ----
        self.selected_category = None
        self.selected_item = None
        self.num_recs = 3

        self.container = ctk.CTkFrame(self, fg_color=BG)
        self.container.pack(fill="both", expand=True)
        self.current_frame = None

        self.show_welcome_screen()

    # --------------------------------------------------------
    def _switch_to(self, builder):
        if self.current_frame is not None:
            self.current_frame.destroy()
        self.current_frame = ctk.CTkFrame(self.container, fg_color=BG)
        self.current_frame.pack(fill="both", expand=True)
        builder(self.current_frame)

    def _build_topbar(self, parent, title, subtitle=None, back_command=None):
        bar = ctk.CTkFrame(parent, fg_color="transparent")
        bar.pack(fill="x", padx=40, pady=(28, 10))

        left = ctk.CTkFrame(bar, fg_color="transparent")
        left.pack(side="left", fill="x", expand=True)
        ctk.CTkLabel(left, text=title, font=make_font(24, "bold"),
                     text_color=TEXT_DARK).pack(anchor="w")
        if subtitle:
            ctk.CTkLabel(left, text=subtitle, font=make_font(13),
                         text_color=TEXT_MUTED).pack(anchor="w", pady=(2, 0))

        if back_command:
            ctk.CTkButton(bar, text="⟵ Back", command=back_command, width=100,
                          height=36, fg_color="transparent", text_color=SKY_DARK,
                          hover_color=blend(BG, SKY, 0.3), border_width=2,
                          border_color=SKY).pack(side="right")

    # ==========================================================
    # STEP 1: WELCOME
    # ==========================================================
    def show_welcome_screen(self):
        self._switch_to(self._build_welcome_screen)

    def _build_welcome_screen(self, parent):
        wrapper = ctk.CTkFrame(parent, fg_color="transparent")
        wrapper.pack(expand=True)

        ctk.CTkLabel(wrapper, text="✨", font=make_font(46)).pack(pady=(10, 0))
        ctk.CTkLabel(wrapper, text="Smart Recommender",
                     font=make_font(38, "bold"), text_color=SKY_DARK).pack()
        ctk.CTkLabel(wrapper, text="Tell us something you like — we'll find your next favourite.",
                     font=make_font(15), text_color=TEXT_MUTED).pack(pady=(6, 30))

        steps = ["1. Pick a category", "2. Pick something you like",
                 "3. Get your personal top picks"]
        for step in steps:
            ctk.CTkLabel(wrapper, text=step, font=make_font(14),
                         text_color=TEXT_DARK).pack(pady=3)

        start_btn = PulseButton(wrapper, "GET STARTED  →",
                                 command=self.show_category_screen, width=260)
        start_btn.pack(pady=(34, 0))
        start_btn.start_pulse()

    # ==========================================================
    # STEP 2: CATEGORY SELECTION
    # ==========================================================
    def show_category_screen(self):
        self._switch_to(self._build_category_screen)

    def _build_category_screen(self, parent):
        self._build_topbar(parent, "Choose a Category",
                            "What kind of thing are you looking for?",
                            back_command=self.show_welcome_screen)

        grid = ctk.CTkFrame(parent, fg_color="transparent")
        grid.pack(expand=True, fill="both", padx=60, pady=20)
        grid.grid_columnconfigure((0, 1), weight=1)
        grid.grid_rowconfigure((0, 1), weight=1)

        accents = [SKY, PINK_DARK, PINK, SKY_DARK]
        for i, (name, info) in enumerate(CATEGORIES.items()):
            accent = accents[i % len(accents)]
            card = SoftCard(grid, glow_color=accent, corner_radius=20)
            card.grid(row=i // 2, column=i % 2, padx=16, pady=16, sticky="nsew")

            btn = ctk.CTkButton(
                card.inner, text=f"{info['icon']}\n\n{name}",
                font=make_font(20, "bold"), fg_color="transparent",
                hover_color=blend(CARD_BG, accent, 0.25), text_color=TEXT_DARK,
                height=160, corner_radius=14,
                command=lambda n=name: self._choose_category(n),
            )
            btn.pack(fill="both", expand=True, padx=6, pady=6)

    def _choose_category(self, category_name):
        self.selected_category = category_name
        self.selected_item = None
        self.show_item_screen()

    # ==========================================================
    # STEP 3: ITEM SELECTION
    # ==========================================================
    def show_item_screen(self):
        self._switch_to(self._build_item_screen)

    def _build_item_screen(self, parent):
        category = self.selected_category
        info = CATEGORIES[category]

        self._build_topbar(parent, f"{info['icon']} {category}",
                            "Pick something you already like",
                            back_command=self.show_category_screen)

        scroll = ctk.CTkScrollableFrame(parent, fg_color="transparent",
                                         height=340)
        scroll.pack(fill="both", expand=True, padx=50, pady=(0, 10))
        scroll.grid_columnconfigure((0, 1, 2), weight=1)

        self.item_buttons = {}

        def select_item(name):
            self.selected_item = name
            for title, btn in self.item_buttons.items():
                if title == name:
                    btn.configure(fg_color=SKY_DARK, text_color="#FFFFFF")
                else:
                    btn.configure(fg_color=CARD_BG, text_color=TEXT_DARK)

        for i, title in enumerate(info["items"]):
            btn = ctk.CTkButton(
                scroll, text=title, font=make_font(14, "bold"),
                fg_color=CARD_BG, text_color=TEXT_DARK, hover_color=blend(CARD_BG, SKY, 0.3),
                border_width=2, border_color=blend(BG, SKY, 0.4),
                height=54, corner_radius=14,
                command=lambda n=title: select_item(n),
            )
            btn.grid(row=i // 3, column=i % 3, padx=8, pady=8, sticky="ew")
            self.item_buttons[title] = btn

        # ---- How many recommendations? ----
        options_row = ctk.CTkFrame(parent, fg_color="transparent")
        options_row.pack(fill="x", padx=50, pady=(6, 4))

        ctk.CTkLabel(options_row, text="How many recommendations?",
                     font=make_font(13, "bold"), text_color=TEXT_DARK).pack(side="left")

        self.count_lbl = ctk.CTkLabel(options_row, text=str(self.num_recs),
                                       font=make_font(13, "bold"), text_color=SKY_DARK)
        self.count_lbl.pack(side="right", padx=(0, 10))

        def on_slide(value):
            self.num_recs = int(value)
            self.count_lbl.configure(text=str(self.num_recs))

        slider = ctk.CTkSlider(options_row, from_=1, to=6, number_of_steps=5,
                               command=on_slide, progress_color=SKY_DARK,
                               button_color=PINK_DARK, button_hover_color=PINK)
        slider.set(self.num_recs)
        slider.pack(side="right", fill="x", expand=True, padx=10)

        # ---- Continue button ----
        continue_btn = PulseButton(parent, "GET MY RECOMMENDATIONS  →",
                                    command=self._on_get_recommendations)
        continue_btn.pack(padx=50, pady=(16, 24), fill="x")
        continue_btn.start_pulse()

    def _on_get_recommendations(self):
        if not self.selected_item:
            self._flash_warning("Please pick something you like first! 👆")
            return
        self.show_results_screen()

    def _flash_warning(self, message):
        # A lightweight inline warning instead of a popup, so the flow feels smooth.
        if hasattr(self, "_warning_lbl") and self._warning_lbl.winfo_exists():
            self._warning_lbl.configure(text=message)
            return
        self._warning_lbl = ctk.CTkLabel(self.current_frame, text=message,
                                          font=make_font(13, "bold"), text_color=PINK_DARK)
        self._warning_lbl.pack(pady=(0, 8))

    # ==========================================================
    # STEP 4: RESULTS
    # ==========================================================
    def show_results_screen(self):
        self._switch_to(self._build_results_screen)

    def _build_results_screen(self, parent):
        category = self.selected_category
        chosen = self.selected_item
        info = CATEGORIES[category]

        self._build_topbar(parent, "Your Recommendations",
                            f"Because you liked \"{chosen}\" {info['icon']}",
                            back_command=self.show_item_screen)

        scroll = ctk.CTkScrollableFrame(parent, fg_color="transparent")
        scroll.pack(fill="both", expand=True, padx=50, pady=(0, 10))

        recommendations = get_recommendations(category, chosen, self.num_recs)

        if not recommendations:
            ctk.CTkLabel(scroll, text="No other items to compare in this category yet.",
                         font=make_font(14), text_color=TEXT_MUTED).pack(pady=40)
        else:
            accents = [SKY, PINK_DARK, PINK, SKY_DARK]
            for i, (title, score, reason) in enumerate(recommendations):
                accent = accents[i % len(accents)]
                card = SoftCard(scroll, glow_color=accent, corner_radius=16)
                card.pack(fill="x", pady=8)
                row = ctk.CTkFrame(card.inner, fg_color="transparent")
                row.pack(fill="x", padx=18, pady=14)

                rank_lbl = ctk.CTkLabel(row, text=f"#{i + 1}", font=make_font(20, "bold"),
                                         text_color=accent, width=50)
                rank_lbl.pack(side="left", padx=(0, 12))

                text_col = ctk.CTkFrame(row, fg_color="transparent")
                text_col.pack(side="left", fill="x", expand=True)

                ctk.CTkLabel(text_col, text=title, font=make_font(17, "bold"),
                             text_color=TEXT_DARK, anchor="w").pack(fill="x")
                ctk.CTkLabel(text_col,
                             text=f"Because you both love: {reason}",
                             font=make_font(12), text_color=TEXT_MUTED,
                             anchor="w").pack(fill="x")

                match_pct = f"{score * 100:.0f}%"
                match_lbl = ctk.CTkLabel(row, text=f"{match_pct}\nmatch",
                                          font=make_font(14, "bold"),
                                          text_color=SKY_DARK, justify="center")
                match_lbl.pack(side="right", padx=(12, 0))

        btn_row = ctk.CTkFrame(parent, fg_color="transparent")
        btn_row.pack(pady=20)

        ctk.CTkButton(btn_row, text="Pick Another Item", command=self.show_item_screen,
                     fg_color=CARD_BG, text_color=SKY_DARK, border_width=2,
                     border_color=SKY, hover_color=blend(BG, SKY, 0.3),
                     width=200, height=46).grid(row=0, column=0, padx=10)

        ctk.CTkButton(btn_row, text="Start Over", command=self.show_welcome_screen,
                     fg_color=PINK_DARK, hover_color=PINK, text_color="#FFFFFF",
                     width=200, height=46).grid(row=0, column=1, padx=10)


def main():
    app = RecommenderApp()
    app.mainloop()


if __name__ == "__main__":
    main()