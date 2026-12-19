"""واجهة Tkinter لرسم المتاهة وتشغيل الخوارزميات وعرض نتائجها."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk
from typing import Callable

from algorithms import ALGORITHMS, SearchResult
from environment import Grid, Position, Terrain
from maze_gen import generate_maze


# الألوان المستخدمة لتوحيد مظهر عناصر الواجهة وحالات الخلايا.
COLORS = {
    "background": "#111827",
    "panel": "#1F2937",
    "panel_alt": "#273449",
    "canvas": "#0B1220",
    "empty": "#E5E7EB",
    "grid_line": "#CBD5E1",
    "wall": "#334155",
    "mud": "#B7791F",
    "water": "#168AAD",
    "start": "#22C55E",
    "goal": "#EF4444",
    "visited": "#8B5CF6",
    "path": "#FACC15",
    "agent": "#F97316",
    "text": "#F9FAFB",
    "muted": "#9CA3AF",
    "accent": "#38BDF8",
}


# ربط أوضاع الرسم بأنواع الأرضيات التي تظهر على الشبكة.
MODE_LABELS = {
    "start": "تحديد البداية",
    "goal": "تحديد الهدف",
    "wall": "رسم جدار",
    "mud": "طين (5)",
    "water": "ماء (3)",
    "erase": "مسح",
}


# إدارة حالة التطبيق والرسم والرسوم المتحركة.
class MazeApp:
    """واجهة متجاوبة لتجربة البحث عن المسارات."""

    # إعداد النافذة وحالة المتاهة وبناء عناصر الواجهة.
    def __init__(self, root: tk.Tk) -> None:
        """أنشئ التطبيق واربط أحداث الفأرة."""
        self.root = root
        self.root.title("Maze Solver | AI Pathfinding Studio")
        self.root.geometry("1220x820")
        self.root.minsize(940, 650)
        self.root.configure(bg=COLORS["background"])

        self.grid = Grid(20, 20)
        self.mode = "wall"
        self.diagonal = False
        self.last_painted: Position | None = None
        self.visited: set[Position] = set()
        self.visited_sequence: dict[Position, int] = {}
        self.path: set[Position] = set()
        self.agent: Position | None = None
        self.last_result: SearchResult | None = None
        self.animation_steps: list[tuple[str, Position]] = []
        self.animation_index = 0
        self.step_mode = False
        self.animation_job: str | None = None
        self.cell_size = 24.0
        self.canvas_offset = (0.0, 0.0)
        self._build_style()
        self._build_layout()
        self._draw_grid()

    # ضبط نمط عناصر ttk لتوافق ألوان الواجهة.
    def _build_style(self) -> None:
        """هيئ الألوان والخطوط لعناصر Tkinter القياسية."""
        style = ttk.Style(self.root)
        style.theme_use("clam")
        style.configure(
            "TCombobox",
            fieldbackground=COLORS["panel_alt"],
            background=COLORS["panel_alt"],
            foreground=COLORS["text"],
            arrowcolor=COLORS["text"],
            bordercolor=COLORS["panel_alt"],
        )
        style.map(
            "TCombobox",
            fieldbackground=[("readonly", COLORS["panel_alt"])],
            foreground=[("readonly", COLORS["text"])],
        )
        style.configure(
            "Treeview",
            background=COLORS["panel"],
            fieldbackground=COLORS["panel"],
            foreground=COLORS["text"],
            rowheight=27,
            borderwidth=0,
        )
        style.configure(
            "Treeview.Heading",
            background=COLORS["panel_alt"],
            foreground=COLORS["text"],
            font=("Segoe UI", 9, "bold"),
        )

    # ترتيب لوحة التحكم والشبكة والإحصاءات وشريط الحالة.
    def _build_layout(self) -> None:
        """أنشئ مكونات النافذة في تخطيط قابل لتغيير الحجم."""
        header = tk.Frame(self.root, bg=COLORS["background"])
        header.pack(fill="x", padx=20, pady=(16, 10))
        tk.Label(
            header,
            text="MAZE SOLVER",
            bg=COLORS["background"],
            fg=COLORS["text"],
            font=("Segoe UI", 20, "bold"),
        ).pack(side="left")
        tk.Label(
            header,
            text="AI PATHFINDING STUDIO",
            bg=COLORS["background"],
            fg=COLORS["accent"],
            font=("Segoe UI", 9, "bold"),
        ).pack(side="left", padx=(12, 0), pady=(8, 0))

        body = tk.Frame(self.root, bg=COLORS["background"])
        body.pack(fill="both", expand=True, padx=16, pady=(0, 12))
        body.columnconfigure(1, weight=1)
        body.rowconfigure(0, weight=1)

        self.controls = tk.Frame(body, bg=COLORS["panel"], width=255)
        self.controls.grid(row=0, column=0, sticky="ns", padx=(0, 12))
        self.controls.grid_propagate(False)
        self.control_canvas = tk.Canvas(
            self.controls, bg=COLORS["panel"], highlightthickness=0, width=255
        )
        self.control_scrollbar = ttk.Scrollbar(
            self.controls, orient="vertical", command=self.control_canvas.yview
        )
        self.control_canvas.configure(yscrollcommand=self.control_scrollbar.set)
        self.control_scrollbar.pack(side="right", fill="y")
        self.control_canvas.pack(side="left", fill="both", expand=True)
        self.control_content = tk.Frame(self.control_canvas, bg=COLORS["panel"])
        self.control_window = self.control_canvas.create_window(
            (0, 0), window=self.control_content, anchor="nw"
        )
        self.control_content.bind("<Configure>", self._update_control_scrollregion)
        self.control_canvas.bind("<Configure>", self._resize_control_content)
        self.control_canvas.bind_all("<MouseWheel>", self._scroll_controls)
        self._build_controls()

        self.workspace = tk.Frame(body, bg=COLORS["panel"])
        self.workspace.grid(row=0, column=1, sticky="nsew")
        self.workspace.rowconfigure(0, weight=1)
        self.workspace.columnconfigure(0, weight=1)
        self.canvas = tk.Canvas(
            self.workspace,
            bg=COLORS["canvas"],
            highlightthickness=0,
            cursor="crosshair",
        )
        self.canvas.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)
        self.canvas.bind("<Configure>", self._on_canvas_resize)
        self.canvas.bind("<Button-1>", self._on_left_press)
        self.canvas.bind("<B1-Motion>", self._on_drag)
        self.canvas.bind("<ButtonRelease-1>", self._on_release)
        self.canvas.bind("<Button-3>", self._on_right_click)
        self.canvas.bind("<B3-Motion>", self._on_right_drag)

        self.stats_frame = tk.Frame(self.workspace, bg=COLORS["panel"])
        self.stats_frame.grid(row=1, column=0, sticky="ew", padx=10, pady=(0, 10))
        self.stat_vars: dict[str, tk.StringVar] = {}
        self._build_stats()

        self.status_var = tk.StringVar(value="جاهز — اختر وضعًا وارسم على الشبكة.")
        status = tk.Label(
            self.root,
            textvariable=self.status_var,
            anchor="w",
            bg=COLORS["panel_alt"],
            fg=COLORS["text"],
            padx=14,
            pady=8,
            font=("Segoe UI", 9),
        )
        status.pack(fill="x", side="bottom")

    # إنشاء عناصر التحكم في حجم الشبكة والخوارزمية وأوضاع الرسم.
    def _build_controls(self) -> None:
        """أضف أدوات الإعداد والرسم والحل إلى اللوحة الجانبية."""
        self._section_title(self.control_content, "إعدادات الشبكة")
        self.size_var = tk.IntVar(value=20)
        self._slider(
            self.control_content,
            "الحجم: 10 × 10 إلى 40 × 40",
            self.size_var,
            10,
            40,
            self._resize_grid,
        )
        self._section_title(self.control_content, "الخوارزمية")
        self.algorithm_var = tk.StringVar(value="A*")
        self._combo(self.control_content, "طريقة البحث", self.algorithm_var, list(ALGORITHMS))
        self.heuristic_var = tk.StringVar(value="Manhattan")
        self.heuristic_combo = self._combo(
            self.control_content, "الدالة الإرشادية", self.heuristic_var, ["Manhattan"]
        )
        self.diagonal_var = tk.BooleanVar(value=False)
        tk.Checkbutton(
            self.control_content,
            text="السماح بالحركة القطرية",
            variable=self.diagonal_var,
            command=self._toggle_diagonal,
            bg=COLORS["panel"],
            fg=COLORS["text"],
            selectcolor=COLORS["panel_alt"],
            activebackground=COLORS["panel"],
            activeforeground=COLORS["text"],
            font=("Segoe UI", 9),
            anchor="w",
        ).pack(fill="x", padx=14, pady=(2, 8))

        self._section_title(self.control_content, "أدوات الرسم")
        for mode, label in MODE_LABELS.items():
            self._button(
                self.control_content,
                label,
                lambda selected=mode: self._set_mode(selected),
                compact=True,
            )

        self._section_title(self.control_content, "التنفيذ")
        self._button(self.control_content, "▶  حل المتاهة", self._solve)
        self._button(self.control_content, "⏭  خطوة بخطوة", self._step_action)
        self._button(self.control_content, "مقارنة كل الخوارزميات", self._compare_all)
        self.speed_var = tk.IntVar(value=6)
        self._slider(
            self.control_content, "سرعة الحركة", self.speed_var, 1, 10
        )

        self._section_title(self.control_content, "إدارة المتاهة")
        self._button(self.control_content, "متاهة عشوائية", self._random_maze, compact=True)
        self._button(self.control_content, "مسح المسار", self._clear_path, compact=True)
        self._button(self.control_content, "مسح الجدران", self._clear_walls, compact=True)
        self._button(self.control_content, "إعادة ضبط الكل", self._reset, compact=True)
        self._build_legend()

    # ضبط مساحة التمرير والالتزام بعرض لوحة التحكم.
    def _update_control_scrollregion(self, _event: tk.Event) -> None:
        """حدّث مساحة التمرير عند تغير ارتفاع محتوى اللوحة."""
        self.control_canvas.configure(scrollregion=self.control_canvas.bbox("all"))

    # تغيير عرض محتوى لوحة التحكم ليناسب إطار التمرير.
    def _resize_control_content(self, event: tk.Event) -> None:
        """حافظ على عرض المحتوى مساويًا لعرض لوحة التحكم."""
        self.control_canvas.itemconfigure(self.control_window, width=event.width)

    # تمرير عناصر التحكم عند استخدام عجلة الفأرة فوق اللوحة.
    def _scroll_controls(self, event: tk.Event) -> None:
        """حرّك اللوحة عند تمرير عجلة الفأرة."""
        if self._widget_is_descendant(event.widget, self.controls):
            self.control_canvas.yview_scroll(int(-event.delta / 120), "units")

    # فحص علاقة عنصر الواجهة بلوحة التحكم قبل تمريرها.
    def _widget_is_descendant(self, widget: tk.Widget, parent: tk.Widget) -> bool:
        """أعد True عندما يكون العنصر داخل اللوحة الجانبية."""
        current: tk.Widget | None = widget
        while current is not None:
            if current == parent:
                return True
            current = current.master
        return False

    # إنشاء مجموعة عنوان قصيرة داخل لوحة التحكم.
    def _section_title(self, parent: tk.Widget, text: str) -> None:
        """اعرض عنوان قسم واضحًا."""
        tk.Label(
            parent,
            text=text,
            bg=COLORS["panel"],
            fg=COLORS["accent"],
            font=("Segoe UI", 10, "bold"),
            anchor="w",
        ).pack(fill="x", padx=14, pady=(10, 5))

    # إنشاء زر موحد بالألوان والحجم المناسبين.
    def _button(
        self,
        parent: tk.Widget,
        text: str,
        command: Callable[[], None],
        compact: bool = False,
    ) -> None:
        """أضف زرًا بتنسيق ثابت ووظيفة محددة."""
        button = tk.Button(
            parent,
            text=text,
            command=command,
            bg=COLORS["panel_alt"],
            fg=COLORS["text"],
            activebackground=COLORS["accent"],
            activeforeground=COLORS["background"],
            relief="flat",
            cursor="hand2",
            font=("Segoe UI", 9, "bold" if not compact else "normal"),
            padx=8,
            pady=7 if not compact else 4,
        )
        button.pack(fill="x", padx=12, pady=2)

    # إنشاء قائمة منسدلة مضبوطة على نمط النافذة.
    def _combo(
        self, parent: tk.Widget, label: str, variable: tk.StringVar, values: list[str]
    ) -> ttk.Combobox:
        """أضف تسمية وقائمة منسدلة."""
        tk.Label(
            parent,
            text=label,
            bg=COLORS["panel"],
            fg=COLORS["muted"],
            anchor="w",
            font=("Segoe UI", 8),
        ).pack(fill="x", padx=14, pady=(4, 2))
        combo = ttk.Combobox(
            parent, textvariable=variable, values=values, state="readonly"
        )
        combo.pack(fill="x", padx=12, pady=(0, 4))
        return combo

    # إنشاء منزلق بقيمة صحيحة ودالة استدعاء عند التغيير.
    def _slider(
        self,
        parent: tk.Widget,
        label: str,
        variable: tk.IntVar,
        minimum: int,
        maximum: int,
        command: Callable[[str], None] | None = None,
    ) -> None:
        """أضف منزلقًا لاختيار الحجم أو السرعة."""
        tk.Label(
            parent,
            text=label,
            bg=COLORS["panel"],
            fg=COLORS["muted"],
            anchor="w",
            font=("Segoe UI", 8),
        ).pack(fill="x", padx=14, pady=(4, 0))
        tk.Scale(
            parent,
            from_=minimum,
            to=maximum,
            variable=variable,
            orient="horizontal",
            command=command,
            bg=COLORS["panel"],
            fg=COLORS["text"],
            troughcolor=COLORS["panel_alt"],
            highlightthickness=0,
            showvalue=True,
            font=("Segoe UI", 8),
        ).pack(fill="x", padx=10, pady=(0, 3))

    # عرض مفتاح الألوان لتوضيح معنى كل حالة في الشبكة.
    def _build_legend(self) -> None:
        """ارسم عناصر مفتاح الألوان أسفل أزرار التحكم."""
        self._section_title(self.control_content, "دليل الألوان")
        legend = [
            ("فارغ", COLORS["empty"]),
            ("بداية", COLORS["start"]),
            ("هدف", COLORS["goal"]),
            ("جدار", COLORS["wall"]),
            ("طين 5", COLORS["mud"]),
            ("ماء 3", COLORS["water"]),
            ("استكشاف", COLORS["visited"]),
            ("المسار", COLORS["path"]),
            ("الوكيل", COLORS["agent"]),
        ]
        grid = tk.Frame(self.control_content, bg=COLORS["panel"])
        grid.pack(fill="x", padx=12, pady=(0, 10))
        for index, (label, color) in enumerate(legend):
            row, col = divmod(index, 2)
            item = tk.Frame(grid, bg=COLORS["panel"])
            item.grid(row=row, column=col, sticky="w", padx=3, pady=2)
            tk.Label(item, text="  ", bg=color).pack(side="left", padx=(0, 4))
            tk.Label(
                item,
                text=label,
                bg=COLORS["panel"],
                fg=COLORS["muted"],
                font=("Segoe UI", 8),
            ).pack(side="left")

    # إنشاء بطاقات الإحصاءات التي تتحدث بعد كل تشغيل.
    def _build_stats(self) -> None:
        """جهز حقول الخوارزمية والعقد والطول والتكلفة والزمن."""
        fields = [
            ("algorithm", "الخوارزمية", "—"),
            ("nodes", "العقد المستكشفة", "—"),
            ("length", "طول المسار", "—"),
            ("cost", "التكلفة", "—"),
            ("time", "الزمن (ms)", "—"),
        ]
        for index, (key, title, initial) in enumerate(fields):
            card = tk.Frame(self.stats_frame, bg=COLORS["panel_alt"])
            card.pack(side="left", fill="x", expand=True, padx=(0 if index == 0 else 5, 0))
            tk.Label(
                card,
                text=title,
                bg=COLORS["panel_alt"],
                fg=COLORS["muted"],
                font=("Segoe UI", 8),
            ).pack(anchor="w", padx=8, pady=(5, 0))
            value = tk.StringVar(value=initial)
            self.stat_vars[key] = value
            tk.Label(
                card,
                textvariable=value,
                bg=COLORS["panel_alt"],
                fg=COLORS["text"],
                font=("Segoe UI", 10, "bold"),
            ).pack(anchor="w", padx=8, pady=(0, 5))

    # إعادة حساب حجم الخلايا عند تغيير مساحة الرسم.
    def _on_canvas_resize(self, _event: tk.Event) -> None:
        """أعد رسم الشبكة لتناسب حجم اللوحة الحالي."""
        self._draw_grid()

    # حساب موضع وحجم الخلايا ثم رسمها وحالاتها المرئية.
    def _draw_grid(self) -> None:
        """ارسم خلايا المتاهة مع الجدران والأرضيات والمسار."""
        if not hasattr(self, "canvas"):
            return
        width = max(1, self.canvas.winfo_width())
        height = max(1, self.canvas.winfo_height())
        margin = 12
        self.cell_size = max(
            2.0,
            min(
                (width - 2 * margin) / self.grid.cols,
                (height - 2 * margin) / self.grid.rows,
            ),
        )
        grid_width = self.cell_size * self.grid.cols
        grid_height = self.cell_size * self.grid.rows
        self.canvas_offset = (
            (width - grid_width) / 2,
            (height - grid_height) / 2,
        )
        self.canvas.delete("all")
        for row in range(self.grid.rows):
            for col in range(self.grid.cols):
                position = (row, col)
                x1 = self.canvas_offset[0] + col * self.cell_size
                y1 = self.canvas_offset[1] + row * self.cell_size
                x2, y2 = x1 + self.cell_size, y1 + self.cell_size
                color = self._cell_color(position)
                self.canvas.create_rectangle(
                    x1,
                    y1,
                    x2,
                    y2,
                    fill=color,
                    outline=COLORS["grid_line"],
                    width=0.6,
                )
                if position == self.grid.start:
                    self._draw_cell_label(x1, y1, x2, y2, "S")
                elif position == self.grid.goal:
                    self._draw_cell_label(x1, y1, x2, y2, "G")
                elif position == self.agent:
                    self.canvas.create_oval(
                        x1 + self.cell_size * 0.24,
                        y1 + self.cell_size * 0.24,
                        x2 - self.cell_size * 0.24,
                        y2 - self.cell_size * 0.24,
                        fill=COLORS["agent"],
                        outline="white",
                        width=1.5,
                    )

    # اختيار لون الخلية وفق ترتيب الأولوية للحالات.
    def _cell_color(self, position: Position) -> str:
        """أعد لون الحالة المعروضة في الخلية."""
        if position == self.grid.start:
            return COLORS["start"]
        if position == self.grid.goal:
            return COLORS["goal"]
        if position == self.agent:
            return COLORS["agent"]
        if position in self.path:
            return COLORS["path"]
        if position in self.visited:
            return self._visited_color(position)
        if position in self.grid.walls:
            return COLORS["wall"]
        terrain = self.grid.terrain.get(position)
        if terrain == Terrain.MUD:
            return COLORS["mud"]
        if terrain == Terrain.WATER:
            return COLORS["water"]
        return COLORS["empty"]

    # مزج لون البداية والنهاية لتمييز ترتيب استكشاف الحالات.
    def _visited_color(self, position: Position) -> str:
        """أعد لونًا متدرجًا حسب ترتيب زيارة الخلية."""
        first = tuple(int(COLORS["accent"][index:index + 2], 16) for index in (1, 3, 5))
        last = tuple(int(COLORS["visited"][index:index + 2], 16) for index in (1, 3, 5))
        total = max(1, (self.last_result.nodes_explored - 1) if self.last_result else 1)
        ratio = min(1.0, self.visited_sequence.get(position, 0) / total)
        channels = tuple(
            round(start + (end - start) * ratio)
            for start, end in zip(first, last)
        )
        return "#" + "".join(f"{channel:02X}" for channel in channels)

    # إضافة حرف واضح لخليتي البداية والهدف.
    def _draw_cell_label(
        self, x1: float, y1: float, x2: float, y2: float, label: str
    ) -> None:
        """ارسم رمز البداية أو الهدف داخل الخلية."""
        if self.cell_size >= 11:
            self.canvas.create_text(
                (x1 + x2) / 2,
                (y1 + y2) / 2,
                text=label,
                fill="white",
                font=("Segoe UI", max(7, int(self.cell_size * 0.42)), "bold"),
            )

    # تحويل إحداثيات الفأرة إلى موقع خلية صالح.
    def _position_from_event(self, event: tk.Event) -> Position | None:
        """أعد إحداثيات الخلية التي تقع تحت المؤشر."""
        col = int((event.x - self.canvas_offset[0]) // self.cell_size)
        row = int((event.y - self.canvas_offset[1]) // self.cell_size)
        position = (row, col)
        return position if self.grid.is_valid(position) else None

    # تنفيذ فعل وضع المؤشر الحالي على خلية.
    def _apply_mode(self, position: Position, erase: bool = False) -> None:
        """طبق أداة الرسم أو المسح على الخلية."""
        try:
            if erase or self.mode == "erase":
                if position in (self.grid.start, self.grid.goal):
                    self._set_status("لا يمكن مسح نقطة البداية أو الهدف.")
                    return
                self.grid.remove_wall(position)
                self.grid.clear_terrain(position)
            elif self.mode == "start":
                if position == self.grid.goal or position in self.grid.walls:
                    self._set_status("اختر خلية مفتوحة غير الهدف لتكون البداية.")
                    return
                self.grid.clear_terrain(position)
                self.grid.start = position
            elif self.mode == "goal":
                if position == self.grid.start or position in self.grid.walls:
                    self._set_status("اختر خلية مفتوحة غير البداية لتكون الهدف.")
                    return
                self.grid.clear_terrain(position)
                self.grid.goal = position
            elif self.mode == "wall":
                self.grid.set_wall(position)
            elif self.mode in ("mud", "water"):
                terrain = Terrain.MUD if self.mode == "mud" else Terrain.WATER
                self.grid.set_terrain(position, terrain)
            else:
                self._set_status("وضع الرسم المختار غير معروف.")
                return
            self._clear_visuals()
            self._draw_grid()
            self._set_status(f"تم تحديث الخلية {position}.")
        except ValueError as error:
            self._set_status(str(error))

    # بدء الرسم أو نقل البداية والهدف بالنقر الأيسر.
    def _on_left_press(self, event: tk.Event) -> None:
        """ابدأ عملية الرسم واحفظ زر الفأرة المستخدم."""
        self.last_painted = None
        position = self._position_from_event(event)
        if position is not None:
            self._apply_mode(position)
            self.last_painted = position

    # متابعة الرسم المستمر أثناء سحب الزر الأيسر.
    def _on_drag(self, event: tk.Event) -> None:
        """ارسم الخلايا التي يمر بها السحب مرة واحدة."""
        position = self._position_from_event(event)
        if position is not None and position != self.last_painted:
            self._apply_mode(position)
            self.last_painted = position

    # إنهاء حالة السحب الحالية.
    def _on_release(self, _event: tk.Event) -> None:
        """أعد زر السحب إلى حالته المحايدة."""
        self.last_painted = None

    # تنفيذ مسح مباشر بالزر الأيمن.
    def _on_right_click(self, event: tk.Event) -> None:
        """امسح الجدار أو الأرضية من الخلية المختارة."""
        position = self._position_from_event(event)
        if position is not None:
            self._apply_mode(position, erase=True)

    # متابعة المسح بالزر الأيمن أثناء السحب.
    def _on_right_drag(self, event: tk.Event) -> None:
        """امسح كل خلية يمر بها السحب بالزر الأيمن."""
        position = self._position_from_event(event)
        if position is not None and position != self.last_painted:
            self._apply_mode(position, erase=True)
            self.last_painted = position

    # تحديد أداة الرسم وتحديث رسالة الحالة.
    def _set_mode(self, mode: str) -> None:
        """اختر وضعًا صالحًا لتعديل الشبكة."""
        if mode not in MODE_LABELS:
            self._set_status("وضع الرسم غير صالح.")
            return
        self.mode = mode
        self._set_status(f"الوضع الحالي: {MODE_LABELS[mode]}.")

    # تنفيذ بحث جديد وتجهيز خطوات العرض المرئي.
    def _run_search(self, step_mode: bool) -> None:
        """شغّل الخوارزمية المحددة وخزّن تسلسل العرض."""
        self._cancel_animation()
        try:
            self.grid.validate()
            algorithm = ALGORITHMS[self.algorithm_var.get()]
            if self.algorithm_var.get() in ("A*", "Greedy"):
                result = algorithm(
                    self.grid,
                    diagonal=self.diagonal,
                    heuristic=self.heuristic_var.get(),
                )
            else:
                result = algorithm(self.grid, diagonal=self.diagonal)
        except (ValueError, KeyError) as error:
            self._set_status(f"تعذر تشغيل البحث: {error}")
            return

        self.last_result = result
        self.visited.clear()
        self.visited_sequence.clear()
        self.path.clear()
        self.agent = None
        self.animation_steps = [
            ("visited", position) for position in result.visited_order
        ]
        if result.found:
            self.animation_steps.extend(("path", position) for position in result.path)
        self.animation_index = 0
        self.step_mode = step_mode
        self._update_stats(result)
        self._draw_grid()
        if not result.found:
            self._set_status("لا يوجد مسار يصل إلى الهدف.")
        elif step_mode:
            self._set_status("وضع الخطوات: اضغط «خطوة بخطوة» لعرض الحركة التالية.")
        else:
            self._set_status("تم إيجاد مسار — جارٍ عرض خطوات البحث.")
            self._advance_animation()

    # بدء الحل المتحرك تلقائيًا.
    def _solve(self) -> None:
        """شغّل البحث وابدأ الرسوم المتحركة."""
        self._run_search(step_mode=False)

    # بدء وضع الخطوات أو التقدم خطوة إضافية.
    def _step_action(self) -> None:
        """ابدأ البحث المتدرج أو اعرض الخطوة التالية."""
        if self.step_mode and self.last_result is not None:
            self._advance_animation()
            return
        self._run_search(step_mode=True)
        if self.last_result and self.last_result.found:
            self._advance_animation()

    # تطبيق حدث واحد أو جدولة الحدث التالي دون حجب النافذة.
    def _advance_animation(self) -> None:
        """اعرض حالة واحدة ثم استخدم root.after عند التشغيل التلقائي."""
        self.animation_job = None
        if self.animation_index >= len(self.animation_steps):
            self.step_mode = False
            if self.last_result and self.last_result.found:
                self._set_status("اكتمل البحث وعُرض المسار إلى الهدف.")
            return
        kind, position = self.animation_steps[self.animation_index]
        self.animation_index += 1
        if kind == "visited":
            self.visited.add(position)
            self.visited_sequence[position] = len(self.visited_sequence)
        else:
            self.path.add(position)
            self.agent = position
        self._draw_grid()
        if not self.step_mode:
            delay = max(25, 260 - self.speed_var.get() * 22)
            self.animation_job = self.root.after(delay, self._advance_animation)

    # إيقاف أي مؤقت سابق قبل إعادة استخدام حالة البحث.
    def _cancel_animation(self) -> None:
        """ألغِ مؤقت الرسوم المتحركة النشط إن وُجد."""
        if self.animation_job is not None:
            self.root.after_cancel(self.animation_job)
            self.animation_job = None

    # عرض بيانات نتيجة البحث في بطاقات الإحصاءات.
    def _update_stats(self, result: SearchResult) -> None:
        """حدّث عدد الحالات وطول المسار والتكلفة والزمن."""
        self.stat_vars["algorithm"].set(self.algorithm_var.get())
        self.stat_vars["nodes"].set(str(result.nodes_explored))
        self.stat_vars["length"].set(str(result.path_length) if result.found else "—")
        self.stat_vars["cost"].set(f"{result.total_cost:.2f}" if result.found else "—")
        self.stat_vars["time"].set(f"{result.time_taken:.2f}")

    # تغيير حجم الشبكة وإنشاء حالة نظيفة بالحجم الجديد.
    def _resize_grid(self, _value: str) -> None:
        """أعد تهيئة الشبكة عند تغيير منزلق الحجم."""
        size = self.size_var.get()
        if size == self.grid.rows == self.grid.cols:
            return
        self._cancel_animation()
        self.grid.resize(size, size)
        self._clear_visuals()
        self._draw_grid()
        self._set_status(f"تم تغيير حجم الشبكة إلى {size} × {size}.")

    # تحديث إعداد الحركة القطرية وإرشاد المستخدم للتخمين.
    def _toggle_diagonal(self) -> None:
        """حدّث اتجاهات الحركة واختر heuristic افتراضيًا مناسبًا."""
        self.diagonal = self.diagonal_var.get()
        heuristic = "Octile" if self.diagonal else "Manhattan"
        self.heuristic_combo.configure(values=[heuristic])
        self.heuristic_var.set(heuristic)
        self._clear_visuals()
        self._draw_grid()

    # إنشاء متاهة جديدة مع ضمان مسار قابل للوصول.
    def _random_maze(self) -> None:
        """ولّد متاهة DFS وأضف إليها جدرانًا عشوائية."""
        self._cancel_animation()
        try:
            generate_maze(self.grid, density=0.16, ensure_solvable=True)
        except ValueError as error:
            self._set_status(f"تعذر إنشاء المتاهة: {error}")
            return
        self._clear_visuals()
        self._draw_grid()
        self._set_status("تم إنشاء متاهة عشوائية مع ضمان وجود حل.")

    # إزالة عرض البحث السابق والإبقاء على تفاصيل المتاهة.
    def _clear_path(self) -> None:
        """امسح نتائج البحث المرئية دون تغيير العوائق."""
        self._cancel_animation()
        self._clear_visuals()
        self._update_stats_placeholder()
        self._draw_grid()
        self._set_status("تم مسح المسار ونتائج البحث.")

    # حذف الجدران والأراضي الموزونة وإبقاء البداية والهدف.
    def _clear_walls(self) -> None:
        """أزل كل العوائق والأرضيات الموزونة من المتاهة."""
        self._cancel_animation()
        self.grid.clear_obstacles()
        self._clear_visuals()
        self._update_stats_placeholder()
        self._draw_grid()
        self._set_status("تم مسح الجدران والأرضيات الموزونة.")

    # إعادة الإعدادات إلى شبكة افتراضية خالية.
    def _reset(self) -> None:
        """أعد التطبيق إلى شبكة 20 × 20 وإعدادات البداية."""
        self._cancel_animation()
        self.size_var.set(20)
        self.grid = Grid(20, 20)
        self.mode = "wall"
        self.algorithm_var.set("A*")
        self.heuristic_var.set("Manhattan")
        self.heuristic_combo.configure(values=["Manhattan"])
        self.diagonal_var.set(False)
        self.diagonal = False
        self._clear_visuals()
        self._update_stats_placeholder()
        self._draw_grid()
        self._set_status("تمت إعادة ضبط المتاهة والإعدادات.")

    # تصفير معلومات الحركة والنتيجة المرئية الحالية.
    def _clear_visuals(self) -> None:
        """أزل الزيارة والمسار والوكيل من حالة العرض."""
        self._cancel_animation()
        self.visited.clear()
        self.visited_sequence.clear()
        self.path.clear()
        self.agent = None
        self.last_result = None
        self.animation_steps.clear()
        self.animation_index = 0
        self.step_mode = False

    # إعادة الإحصاءات إلى حالة عدم وجود تشغيل حديث.
    def _update_stats_placeholder(self) -> None:
        """أعد بطاقات الإحصاءات إلى قيمها الأولية."""
        for variable in self.stat_vars.values():
            variable.set("—")

    # تشغيل كل الخوارزميات على النسخة الحالية من الشبكة.
    def _compare_all(self) -> None:
        """اعرض جدولًا ومخططًا لنتائج الخوارزميات الخمس."""
        try:
            self.grid.validate()
            results: list[tuple[str, SearchResult]] = []
            for name, algorithm in ALGORITHMS.items():
                if name in ("A*", "Greedy"):
                    result = algorithm(
                        self.grid,
                        diagonal=self.diagonal,
                        heuristic=self.heuristic_var.get(),
                    )
                else:
                    result = algorithm(self.grid, diagonal=self.diagonal)
                results.append((name, result))
        except (ValueError, KeyError) as error:
            self._set_status(f"تعذرت المقارنة: {error}")
            return

        window = tk.Toplevel(self.root)
        window.title("مقارنة الخوارزميات")
        window.geometry("850x560")
        window.configure(bg=COLORS["background"])
        tk.Label(
            window,
            text="مقارنة نتائج البحث على المتاهة الحالية",
            bg=COLORS["background"],
            fg=COLORS["text"],
            font=("Segoe UI", 15, "bold"),
        ).pack(anchor="w", padx=18, pady=(16, 10))
        columns = ("algorithm", "found", "nodes", "length", "cost", "time")
        table = ttk.Treeview(window, columns=columns, show="headings", height=7)
        headings = {
            "algorithm": "الخوارزمية",
            "found": "الحل",
            "nodes": "العقد",
            "length": "الطول",
            "cost": "التكلفة",
            "time": "الزمن (ms)",
        }
        widths = {"algorithm": 150, "found": 75, "nodes": 95, "length": 95, "cost": 100, "time": 110}
        for column in columns:
            table.heading(column, text=headings[column])
            table.column(column, width=widths[column], anchor="center")
        table.pack(fill="x", padx=18)
        for name, result in results:
            table.insert(
                "",
                "end",
                values=(
                    name,
                    "نعم" if result.found else "لا",
                    result.nodes_explored,
                    result.path_length if result.found else "—",
                    f"{result.total_cost:.2f}" if result.found else "—",
                    f"{result.time_taken:.2f}",
                ),
            )
        chart = tk.Canvas(
            window, height=235, bg=COLORS["panel"], highlightthickness=0
        )
        chart.pack(fill="both", expand=True, padx=18, pady=16)
        self._draw_comparison_chart(chart, results)
        self._set_status("اكتملت مقارنة الخوارزميات على المتاهة نفسها.")

    # رسم أعمدة العقد المستكشفة في نافذة المقارنة.
    def _draw_comparison_chart(
        self, canvas: tk.Canvas, results: list[tuple[str, SearchResult]]
    ) -> None:
        """قارن عدد الحالات المستكشفة بصريًا."""
        canvas.update_idletasks()
        width = max(500, canvas.winfo_width())
        height = 235
        margin_left, margin_bottom, top = 55, 34, 20
        max_nodes = max((result.nodes_explored for _, result in results), default=1)
        plot_height = height - top - margin_bottom
        canvas.create_text(
            margin_left,
            10,
            text="العقد المستكشفة (الأقل أفضل)",
            fill=COLORS["muted"],
            anchor="w",
            font=("Segoe UI", 9),
        )
        usable_width = width - margin_left - 20
        bar_width = usable_width / max(1, len(results))
        for index, (name, result) in enumerate(results):
            bar_height = (result.nodes_explored / max_nodes) * plot_height
            x1 = margin_left + index * bar_width + bar_width * 0.22
            x2 = margin_left + (index + 1) * bar_width - bar_width * 0.22
            y2 = height - margin_bottom
            y1 = y2 - bar_height
            canvas.create_rectangle(
                x1, y1, x2, y2, fill=COLORS["accent"], outline=""
            )
            canvas.create_text(
                (x1 + x2) / 2,
                max(top + 6, y1 - 9),
                text=str(result.nodes_explored),
                fill=COLORS["text"],
                font=("Segoe UI", 8),
            )
            canvas.create_text(
                (x1 + x2) / 2,
                y2 + 15,
                text=name,
                fill=COLORS["muted"],
                font=("Segoe UI", 8),
            )

    # التحقق من إعدادات الحركة عند تغييرها بواسطة المستخدم.
    def _set_status(self, message: str) -> None:
        """اعرض رسالة مفهومة في شريط الحالة."""
        self.status_var.set(message)
