"""Knapsack Optimization: pastel-pink rounded Tkinter desktop GUI.

Works with the group's ga.py, aco.py, data.py. Only matplotlib is required.
The interface uses native Tkinter + Canvas-drawn rounded cards/shadows.
"""
from __future__ import annotations

import csv
import importlib
import math
import queue
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

import data
import analytics
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure


C = {
    'bg': '#FFF7FB',
    'paper': '#FFFFFF',
    'ink': '#48384C',
    'muted': '#8A798B',
    'pink': '#DE6B9F',
    'pink_dark': '#C64E87',
    'pink_light': '#FFF0F6',
    'pink_mid': '#F9DCE8',
    'pink_band': '#F6D3E2',
    'lavender_band': '#E6DBFA',
    'lavender': '#8F79C8',
    'lavender_light': '#F5F0FF',
    'mint': '#DDF5EB',
    'mint_ink': '#347F6F',
    'outline': '#F3E1E9',
    'shadow': '#E9D8E3',
    'input': '#FFFBFD',
}
FONT = 'Segoe UI'


def _rounded(canvas, x1, y1, x2, y2, r, **kwargs):
    """Draw a filled rounded rectangle, independent of additional UI packages."""
    if x2 <= x1 or y2 <= y1:
        return
    r = min(r, (x2 - x1) / 2, (y2 - y1) / 2)
    points = [
        x1 + r, y1, x2 - r, y1,
        x2, y1, x2, y1 + r,
        x2, y2 - r, x2, y2,
        x2 - r, y2, x1 + r, y2,
        x1, y2, x1, y2 - r,
        x1, y1 + r, x1, y1,
    ]
    return canvas.create_polygon(points, smooth=True, splinesteps=20, **kwargs)


class RoundedPanel(tk.Frame):
    """Content-based rounded container with a subtle layered drop shadow."""

    def __init__(self, parent, fill=None, shadow=True, padding=20, radius=22):
        super().__init__(parent, bg=parent.cget('bg'))
        self.fill = fill or C['paper']
        self.has_shadow = shadow
        self.radius = radius
        self.surface = tk.Canvas(self, bg=self.cget('bg'), bd=0, highlightthickness=0)
        self.surface.place(relx=0, rely=0, relwidth=1, relheight=1)
        offset = 9 if shadow else 0
        self.body = tk.Frame(self, bg=self.fill)
        self.body.pack(fill='both', expand=True,
                       padx=(padding, padding + offset), pady=(padding, padding + offset))
        self.tk.call('lower', self.surface._w, self.body._w)
        self.bind('<Configure>', self._paint)

    def _paint(self, event):
        self.surface.delete('all')
        w, h = event.width, event.height
        inset = 9 if self.has_shadow else 0
        if self.has_shadow:
            _rounded(self.surface, 7, 8, w - 1, h - 1, self.radius,
                     fill='#EFE0E9', outline='')
            _rounded(self.surface, 3, 4, w - 5, h - 5, self.radius,
                     fill='#F7EBF1', outline='')
        _rounded(self.surface, 0, 0, w - inset - 1, h - inset - 1,
                 self.radius, fill=self.fill, outline=C['outline'], width=1)


class SoftButton(tk.Canvas):
    """Rounded, accessible clickable button with hover and disabled states."""

    def __init__(self, parent, text, command, bg='#DE6B9F', fg='white',
                 hover=None, height=42, outlined=False, **kwargs):
        parent_bg = parent.cget('bg')
        canvas_width = kwargs.pop('width', 118)
        super().__init__(parent, bg=parent_bg, highlightthickness=0, bd=0,
                         height=height, width=canvas_width, cursor='hand2',
                         takefocus=1, **kwargs)
        self.caption = text
        self.command = command
        self.base_color = bg
        self.text_color = fg
        self.hover_color = hover or bg
        self.outlined = outlined
        self.enabled = True
        self.hovered = False
        self.bind('<Configure>', self._draw)
        self.bind('<Enter>', self._enter)
        self.bind('<Leave>', self._leave)
        self.bind('<Button-1>', self._click)
        self.bind('<Return>', self._click)
        self.bind('<space>', self._click)

    def set_enabled(self, value):
        self.enabled = bool(value)
        self.configure(cursor='hand2' if self.enabled else 'arrow')
        self._draw()

    def _enter(self, _event):
        self.hovered = True
        self._draw()

    def _leave(self, _event):
        self.hovered = False
        self._draw()

    def _click(self, _event):
        if self.enabled and self.command:
            self.command()

    def _draw(self, _event=None):
        self.delete('all')
        w, h = max(30, self.winfo_width()), max(24, self.winfo_height())
        fill = self.hover_color if self.hovered else self.base_color
        if not self.enabled:
            fill = '#EADFE6'
        if self.outlined:
            _rounded(self, 1, 1, w - 2, h - 2, 13, fill=fill,
                     outline=C['outline'], width=1)
        else:
            _rounded(self, 1, 2, w - 2, h - 1, 13, fill=fill, outline='')
        text_color = self.text_color if self.enabled else '#A99DA8'
        self.create_text(w / 2, h / 2, text=self.caption, fill=text_color,
                         font=(FONT, 10, 'bold'), anchor='center')


class SoftEntry(tk.Canvas):
    """True rounded input outline, with an actual native Tk Entry for editing."""

    def __init__(self, parent, variable, width=180, height=40, bg=None, **kwargs):
        pbg = parent.cget('bg')
        super().__init__(parent, height=height, width=width, bg=pbg,
                         bd=0, highlightthickness=0, **kwargs)
        self.focused = False
        self.entry = tk.Entry(self, textvariable=variable, bg=C['input'],
                              fg=C['ink'], insertbackground=C['ink'],
                              relief='flat', bd=0, font=(FONT, 11))
        self.entry_window = self.create_window(12, 9, window=self.entry, anchor='nw')
        self.entry.bind('<FocusIn>', lambda _e: self._set_focus(True))
        self.entry.bind('<FocusOut>', lambda _e: self._set_focus(False))
        self.bind('<Configure>', self._paint)
        self.bind('<Button-1>', lambda _e: self.entry.focus_set())

    def _set_focus(self, focused):
        self.focused = focused
        self._paint()

    def _paint(self, event=None):
        w = event.width if event is not None else self.winfo_width()
        h = event.height if event is not None else self.winfo_height()
        self.delete('shape')
        _rounded(self, 1, 1, w - 2, h - 2, 11, fill=C['input'],
                 outline=C['pink'] if self.focused else C['outline'],
                 width=2 if self.focused else 1, tags='shape')
        self.tag_lower('shape', self.entry_window)
        self.itemconfigure(self.entry_window, width=max(30, w - 25), height=23)


class HeadingBand(tk.Canvas):
    """Full-width rounded heading band, slightly darker than its card background."""

    def __init__(self, parent, text, fill, foreground, height=44, size=11):
        super().__init__(parent, bg=parent.cget('bg'), height=height,
                         bd=0, highlightthickness=0)
        self.caption = text
        self.band_fill = fill
        self.foreground = foreground
        self.font_size = size
        self.bind('<Configure>', self._paint)

    def _paint(self, event):
        self.delete('all')
        w, h = event.width, event.height
        _rounded(self, 0, 0, w - 1, h - 2, 12,
                 fill=self.band_fill, outline='')
        self.create_text(17, h / 2 - 1, text=self.caption,
                         fill=self.foreground, anchor='w',
                         font=(FONT, self.font_size, 'bold'))


class GradientHeader(tk.Canvas):
    def __init__(self, parent):
        super().__init__(parent, bg=C['bg'], highlightthickness=0, height=137)
        self.bind('<Configure>', self._paint)

    def _paint(self, event):
        self.delete('all')
        w, h = event.width, event.height
        a, b = (255, 232, 241), (244, 235, 255)
        for i in range(0, w + 8, 8):
            t = i / max(w, 1)
            color = '#%02x%02x%02x' % tuple(round(a[j] * (1-t) + b[j] * t) for j in range(3))
            self.create_rectangle(i, 0, i + 8, h, fill=color, outline='')
        self.create_oval(w - 145, -110, w + 90, 120, fill='#F8DFEF', outline='')
        self.create_oval(w - 45, 60, w + 80, 190, fill='#F3D9F7', outline='')
        _rounded(self, 26, 30, 86, 91, 19, fill='#DE6B9F', outline='')
        self.create_text(56, 60, text='K', fill='white', font=(FONT, 28, 'bold'))
        self.create_text(106, 36, text='KNAPSACK STUDIO', anchor='nw',
                         fill=C['ink'], font=(FONT, 23, 'bold'))
        self.create_text(108, 78, text='GA & Ant Colony Optimization  •  Trực quan hóa bài toán cái túi',
                         anchor='nw', fill='#80657D', font=(FONT, 10))


class UsageBar(tk.Canvas):
    """Pastel progress bar for used knapsack capacity."""

    def __init__(self, parent, color):
        super().__init__(parent, height=25, bg=parent.cget('bg'),
                         bd=0, highlightthickness=0)
        self.pct = 0.0
        self.bar_color = color
        self.bind('<Configure>', self._draw)

    def set_percentage(self, pct):
        self.pct = min(100.0, max(0.0, float(pct)))
        self._draw()

    def _draw(self, _event=None):
        self.delete('all')
        w, h = self.winfo_width(), self.winfo_height()
        if w <= 4 or h <= 4:
            return
        _rounded(self, 1, 4, w-1, h-4, 9, fill='#F5ECF2', outline='')
        fill_width = (w-2)*self.pct/100
        if fill_width > 2:
            _rounded(self, 1, 4, 1 + fill_width, h-4, 9,
                     fill=self.bar_color, outline='')


class KnapsackApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title('Knapsack Studio | GA & ACO - Pastel Pink')
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        width, height = min(1420, max(1000, sw-70)), min(870, max(610, sh-95))
        self.geometry(f'{width}x{height}')
        self.minsize(1000, 600)
        self.configure(bg=C['bg'])
        self.items = []
        self.results = {}
        self.dp_reference = None
        self.batch_entries = []
        self.batch_summary = {}
        self.running = False
        self.undo_stack = []  # (list of items, capacity, description, prior selection)
        self.capacity = tk.StringVar(value='100')
        self.vars = {}
        self.status = tk.StringVar(value='Sẵn sàng bắt đầu')
        self._configure_style()
        self._build_ui()
        self.capacity.trace_add('write', self._on_capacity_change)
        self.random_items(10, remember=False)
        # Register all original widgets before Tk's class bindings so that
        # mouse-wheel scrolling works over inputs, cards, labels and charts.
        self._install_wheel_routing()
        self.bind('<Control-z>', self._undo_hotkey, add='+')
        self.bind('<Control-Z>', self._undo_hotkey, add='+')

    def _configure_style(self):
        st = ttk.Style(self)
        st.theme_use('clam')
        st.configure('Pink.Treeview', background='#FFFCFE', fieldbackground='#FFFCFE',
                     foreground=C['ink'], rowheight=32, borderwidth=0,
                     font=(FONT, 10))
        st.configure('Pink.Treeview.Heading', background='#F8EAF1', foreground='#6F526D',
                     font=(FONT, 9, 'bold'), padding=(6, 10), borderwidth=0)
        st.map('Pink.Treeview', background=[('selected', '#F3BED6')],
               foreground=[('selected', '#50334B')])
        st.configure('Pink.TCombobox', fieldbackground=C['input'], background='#F9E6F0',
                     foreground=C['ink'], font=(FONT, 11), padding=9, bordercolor=C['outline'],
                     lightcolor=C['outline'], darkcolor=C['outline'], arrowsize=14)
        st.map('Pink.TCombobox', fieldbackground=[('readonly', C['input'])],
               foreground=[('readonly', C['ink'])])
        st.configure('Pink.Vertical.TScrollbar', background='#F1CADA',
                     troughcolor='#FFF7FB', arrowcolor='#9E728E', bordercolor='#FFF7FB',
                     gripcount=0)
        st.map('Pink.Vertical.TScrollbar', background=[('active', '#E7A6C4')])
        self.option_add('*TCombobox*Listbox.font', (FONT, 11))

    def _label(self, parent, text, size=10, bold=False, color=None, **kw):
        return tk.Label(parent, text=text, bg=parent.cget('bg'),
                        fg=color or C['ink'], font=(FONT, size, 'bold' if bold else 'normal'),
                        **kw)

    def _header(self, body, eyebrow, title, subtitle=None):
        HeadingBand(body, eyebrow.upper(), C['pink_band'], '#984466', height=40,
                    size=11).pack(fill='x', pady=(0, 11))
        self._label(body, title, 16, True).pack(anchor='w', pady=(1, 3))
        if subtitle:
            self._label(body, subtitle, 10, color=C['muted']).pack(anchor='w', pady=(0, 15))
        else:
            tk.Frame(body, height=12, bg=body.cget('bg')).pack()

    def _build_ui(self):
        GradientHeader(self).pack(fill='x', side='top')
        viewport = tk.Frame(self, bg=C['bg'])
        viewport.pack(fill='both', expand=True)
        self.page_canvas = tk.Canvas(viewport, bg=C['bg'], bd=0, highlightthickness=0)
        scrollbar = ttk.Scrollbar(viewport, orient='vertical',
                                  style='Pink.Vertical.TScrollbar',
                                  command=self.page_canvas.yview)
        scrollbar.pack(side='right', fill='y')
        self.page_canvas.pack(side='left', fill='both', expand=True)
        self.page_canvas.configure(yscrollcommand=scrollbar.set)
        self.content = tk.Frame(self.page_canvas, bg=C['bg'])
        self.canvas_window = self.page_canvas.create_window((0, 0), anchor='nw', window=self.content)
        self.content.bind('<Configure>', lambda _e: self.page_canvas.configure(
            scrollregion=self.page_canvas.bbox('all')))
        self.page_canvas.bind('<Configure>', lambda e: self.page_canvas.itemconfigure(
            self.canvas_window, width=e.width))
        self._build_data_card()
        self._build_algorithm_card()
        self._build_results()
        self._build_insights()
        self._build_batch()
        self._build_history()

    def _install_wheel_routing(self):
        # This custom bindtag is BEFORE the native Treeview/Entry/Canvas class
        # binding, so Ctrl-free wheel events never get swallowed by widgets.
        tag = 'KnapsackMouseWheel'
        for sequence in ('<MouseWheel>', '<Button-4>', '<Button-5>'):
            self.bind_class(tag, sequence, self._wheel, add='+')

        def attach(widget):
            tags = widget.bindtags()
            if tag not in tags:
                widget.bindtags((tag,) + tuple(tags))
            for child in widget.winfo_children():
                attach(child)
        attach(self)

    def _wheel(self, event):
        # Scroll page except while moving within the item list.
        if getattr(event, 'num', None) == 4:
            movement = -3
        elif getattr(event, 'num', None) == 5:
            movement = 3
        else:
            delta = getattr(event, 'delta', 0)
            if not delta:
                return 'break'
            # Windows MouseWheel usually uses +/- 120. Touchpads sometimes
            # send smaller deltas; respond even to those.
            amount = max(1, round(abs(delta) / 120 * 3))
            movement = -amount if delta > 0 else amount

        child = event.widget
        tables = [getattr(self, name, None) for name in
                  ('tree', 'chosen_tree', 'batch_tree', 'history_tree', 'compare_tree')]
        while child is not None:
            for table in tables:
                if table is not None and (child is table or child.master is table.master):
                    top, bottom = table.yview()
                    if ((movement < 0 and top > 0) or
                            (movement > 0 and bottom < 1)):
                        table.yview_scroll(movement, 'units')
                        return 'break'
            child = getattr(child, 'master', None)
        self.page_canvas.yview_scroll(movement, 'units')
        return 'break'

    def _build_data_card(self):
        panel = RoundedPanel(self.content)
        panel.pack(fill='x', padx=21, pady=(18, 13))
        body = panel.body
        self._header(body, '01   DỮ LIỆU ĐẦU VÀO', 'Danh sách vật phẩm',
                     'Chuẩn bị các món đồ và giới hạn sức chứa trước khi tối ưu')
        area = tk.Frame(body, bg=C['paper'])
        area.pack(fill='both', expand=True)
        area.columnconfigure(0, weight=3, minsize=290)
        area.columnconfigure(1, weight=7)

        left = tk.Frame(area, bg=C['paper'])
        left.grid(row=0, column=0, sticky='nsew', padx=(0, 23))
        self._label(left, 'Cấu hình túi', 11, True).pack(anchor='w', pady=(0, 10))
        self._label(left, 'Sức chứa tối đa (kg)', 9, color=C['muted']).pack(anchor='w')
        SoftEntry(left, self.capacity).pack(fill='x', pady=(6, 10))
        self.count_label = self._label(left, '0 vật phẩm', 10, True, C['pink_dark'])
        self.count_label.pack(anchor='w', pady=(0, 14))

        row1 = tk.Frame(left, bg=C['paper'])
        row1.pack(fill='x', pady=(0, 7))
        SoftButton(row1, '+  Thêm vật phẩm', self.add_item, bg=C['pink'],
                   hover=C['pink_dark']).pack(side='left', fill='x', expand=True, padx=(0, 6))
        SoftButton(row1, 'Random', lambda: self.random_items(10),
                   bg=C['pink_light'], fg=C['pink_dark'], hover='#FFE4EF', outlined=True).pack(
            side='left', fill='x', expand=True, padx=(6, 0))
        row2 = tk.Frame(left, bg=C['paper'])
        row2.pack(fill='x', pady=(0, 8))
        SoftButton(row2, 'Mở CSV', self.load_csv,
                   bg='#E6F5EE', fg=C['mint_ink'], hover='#D4EDE2', outlined=True).pack(
            side='left', fill='x', expand=True, padx=(0, 5))
        SoftButton(row2, 'Xóa món', self.remove_item,
                   bg='#F6EAF1', fg='#A14B74', hover='#F5DCE9', outlined=True).pack(
            side='left', fill='x', expand=True, padx=5)
        self.undo_button = SoftButton(row2, '↶  Undo', self.undo,
                   bg='#E7E0FA', fg='#65508B', hover='#DCD1F5', outlined=True)
        self.undo_button.pack(side='left', fill='x', expand=True, padx=(5, 0))
        self.undo_button.set_enabled(False)
        self._label(left, 'Bộ dữ liệu mẫu', 9, color=C['muted']).pack(anchor='w', pady=(5, 4))
        sample_row = tk.Frame(left, bg=C['paper'])
        sample_row.pack(fill='x')
        for i, n in enumerate((10, 50, 200)):
            SoftButton(sample_row, f'{n} món', lambda size=n: self.random_items(size),
                       bg='#F7E8F4', fg='#98719A', hover='#EDD5EA',
                       outlined=True, height=36).pack(side='left', fill='x', expand=True,
                                                      padx=(0 if i == 0 else 4, 4 if i < 2 else 0))
        self._label(left, 'Nhấp đúp một dòng để sửa thông tin.', 9,
                    color=C['muted']).pack(anchor='w', pady=(12, 0))

        right = tk.Frame(area, bg=C['paper'])
        right.grid(row=0, column=1, sticky='nsew')
        self._label(right, 'Bảng vật phẩm', 11, True).pack(anchor='w', pady=(0, 10))
        table_frame = tk.Frame(right, bg='#FFF8FC', highlightbackground=C['outline'],
                               highlightthickness=1)
        table_frame.pack(fill='both', expand=True)
        columns = ('stt', 'name', 'weight', 'value', 'ratio')
        self.tree = ttk.Treeview(table_frame, columns=columns, show='headings',
                                 style='Pink.Treeview', height=8, selectmode='extended')
        for key, title, width in [
            ('stt', 'STT', 47), ('name', 'Tên vật phẩm', 200),
            ('weight', 'Khối lượng (kg)', 125), ('value', 'Giá trị', 100),
            ('ratio', 'Giá trị / KL', 112),
        ]:
            self.tree.heading(key, text=title)
            self.tree.column(key, width=width, minwidth=width,
                             anchor='w' if key == 'name' else 'center',
                             stretch=(key == 'name'))
        self.tree.tag_configure('ga', background='#FBE2EF', foreground='#8F3C6B')
        self.tree.tag_configure('aco', background='#EDE6FF', foreground='#7157A3')
        self.tree.tag_configure('both', background='#DCF5EA', foreground='#286C5F')
        self.tree.pack(side='left', fill='both', expand=True)
        scroll = ttk.Scrollbar(table_frame, orient='vertical',
                               style='Pink.Vertical.TScrollbar', command=self.tree.yview)
        self.table_scrollbar = scroll
        scroll.pack(side='right', fill='y')
        self.tree.configure(yscrollcommand=scroll.set)
        self.tree.bind('<Double-1>', self.edit_item)
        # Prevent the user from grabbing a Treeview column divider to resize it.
        self.tree.bind('<Button-1>', self._block_tree_separator, add='+')
        self.tree.bind('<B1-Motion>', self._block_tree_separator, add='+')

        self.totals_label = self._label(right, '', 9, color=C['muted'], anchor='w')
        self.totals_label.pack(fill='x', pady=(10, 0))

    def _entry_row(self, parent, key, label, default):
        var = tk.StringVar(value=default)
        self.vars[key] = var
        row = tk.Frame(parent, bg=parent.cget('bg'))
        row.pack(fill='x', pady=6)
        self._label(row, label, 11, color='#68516B').pack(side='left')
        entry = SoftEntry(row, var, width=175, height=43)
        entry.pack(side='right', fill='x', expand=False)
        return entry

    def _combo_row(self, parent, key, label, choices):
        var = tk.StringVar(value=choices[0])
        self.vars[key] = var
        row = tk.Frame(parent, bg=parent.cget('bg'))
        row.pack(fill='x', pady=6)
        self._label(row, label, 11, color='#68516B').pack(side='left')
        box = ttk.Combobox(row, textvariable=var, values=choices,
                           state='readonly', style='Pink.TCombobox', width=18)
        box.pack(side='right')

    def _algorithm_inner(self, outer, name, color, fill):
        panel = RoundedPanel(outer, fill=fill, shadow=False, padding=17, radius=19)
        panel.grid(row=0, column=0 if name == 'GA' else 1, sticky='nsew',
                   padx=(0, 9) if name == 'GA' else (9, 0))
        heading = name + ('  |  Genetic Algorithm' if name == 'GA'
                          else '  |  Ant Colony Optimization')
        band_fill = '#F5CADE' if name == 'GA' else '#E4D7FB'
        HeadingBand(panel.body, heading, band_fill, color, height=48,
                    size=14).pack(fill='x', pady=(0, 15))
        return panel.body

    def _build_algorithm_card(self):
        panel = RoundedPanel(self.content)
        panel.pack(fill='x', padx=21, pady=(0, 13))
        body = panel.body
        self._header(body, '02   CẤU HÌNH THUẬT TOÁN', 'Tinh chỉnh tham số',
                     'Thay đổi giá trị và quan sát sự khác biệt về nghiệm tối ưu')
        algos = tk.Frame(body, bg=C['paper'])
        algos.pack(fill='x')
        algos.columnconfigure(0, weight=1, uniform='algo')
        algos.columnconfigure(1, weight=1, uniform='algo')
        ga = self._algorithm_inner(algos, 'GA', C['pink_dark'], '#FFF1F6')
        aco = self._algorithm_inner(algos, 'ACO', '#8062B9', '#F5F0FF')
        ga_fields = [
            ('population_size', 'Kích thước quần thể', '50'),
            ('generations', 'Số thế hệ', '100'),
            ('mutation_rate', 'Tỉ lệ đột biến', '0.02'),
            ('crossover_rate', 'Tỉ lệ lai ghép', '0.8'),
            ('tournament_size', 'Số cá thể đấu giải', '3'),
            ('elite_size', 'Số cá thể ưu tú', '1'),
            ('penalty', 'Hệ số phạt', '2'),
            ('seed_ga', 'Seed GA', '42'),
        ]
        for key, label, default in ga_fields:
            self._entry_row(ga, key, label, default)
        self._combo_row(ga, 'selection', 'Phương pháp chọn lọc', ['tournament', 'roulette'])
        self._combo_row(ga, 'crossover', 'Phương pháp lai ghép', ['one_point', 'two_point', 'uniform'])
        self.vars['elitism'] = tk.BooleanVar(value=True)
        tk.Checkbutton(ga, text='Bật Elitism (giữ cá thể tốt)',
                       variable=self.vars['elitism'], fg='#765671',
                       activebackground=ga.cget('bg'), selectcolor='#FFE0EC',
                       bg=ga.cget('bg'), font=(FONT, 11), borderwidth=0).pack(anchor='w', pady=(9, 0))
        aco_fields = [
            ('n_ants', 'Số lượng kiến', '30'),
            ('n_iterations', 'Số vòng lặp', '150'),
            ('alpha', 'Hệ số Alpha', '1'),
            ('beta', 'Hệ số Beta', '5'),
            ('rho', 'Tỉ lệ bay hơi (Rho)', '0.1'),
            ('q', 'Hệ số Q', '1'),
            ('tau0', 'Pheromone ban đầu', '1'),
            ('tau_min', 'Pheromone tối thiểu', '0.01'),
            ('seed_aco', 'Seed ACO', '42'),
        ]
        for key, label, default in aco_fields:
            self._entry_row(aco, key, label, default)
        self._label(aco, 'Gợi ý: alpha = 1, beta = 5, rho = 0.1', 10,
                    color='#9481B3').pack(anchor='w', pady=(7, 0))
        actions = tk.Frame(body, bg=C['paper'])
        actions.pack(fill='x', pady=(15, 0))
        self.run_buttons = []
        for text, mode, fill, ink, hover in [
            ('▶   Chạy GA', 'GA', '#E984B2', '#FFFFFF', '#D66D9F'),
            ('▶   Chạy ACO', 'ACO', '#B8A4E8', '#FFFFFF', '#A58CD8'),
            ('✦   Chạy cả 2 thuật toán', 'Both', '#D965A5', '#FFFFFF', '#C25191'),
        ]:
            btn = SoftButton(actions, text, lambda m=mode: self.run_mode(m),
                             bg=fill, fg=ink, hover=hover, height=47)
            btn.pack(side='left', expand=True, fill='x', padx=5)
            self.run_buttons.append(btn)
        status_row = tk.Frame(body, bg='#FFF1F6')
        status_row.pack(fill='x', pady=(14, 0))
        self.status_label = tk.Label(status_row, textvariable=self.status,
                                     font=(FONT, 10), fg='#A04C7A',
                                     bg='#FFF1F6', anchor='w', padx=13, pady=10)
        self.status_label.pack(fill='x')

    def _make_result(self, host, name, fill, accent):
        card = RoundedPanel(host, fill=fill, shadow=False, padding=16, radius=18)
        card.pack(side='left', expand=True, fill='both', padx=5)
        inner = card.body
        self._label(inner, 'KẾT QUẢ ' + name, 10, True, accent).pack(anchor='w', pady=(0, 8))
        value = self._label(inner, '—', 21, True, accent)
        value.pack(anchor='w')
        self._label(inner, 'Tổng giá trị', 9, color=C['muted']).pack(anchor='w', pady=(0, 7))
        detail = self._label(inner, 'Chưa chạy thuật toán', 9, color=C['ink'],
                             justify='left', anchor='nw')
        detail.pack(fill='both', expand=True)
        self.cards[name] = {'value': value, 'detail': detail}

    def _build_results(self):
        row = tk.Frame(self.content, bg=C['bg'])
        row.pack(fill='x', padx=21, pady=(0, 24))
        row.columnconfigure(0, weight=1, uniform='results')
        row.columnconfigure(1, weight=1, uniform='results')
        left = RoundedPanel(row)
        left.grid(row=0, column=0, sticky='nsew', padx=(0, 7))
        right = RoundedPanel(row)
        right.grid(row=0, column=1, sticky='nsew', padx=(7, 0))
        self._header(left.body, '03   KẾT QUẢ', 'Phương án tối ưu')
        metrics = tk.Frame(left.body, bg=C['paper'])
        metrics.pack(fill='x')
        self.cards = {}
        self._make_result(metrics, 'GA', '#FFF0F6', C['pink_dark'])
        self._make_result(metrics, 'ACO', '#F3EEFF', '#8164B9')
        self.compare_label = self._label(left.body,
            'Chạy cả hai thuật toán để xem so sánh.', 10,
            color='#82667B', justify='left', anchor='w', wraplength=440)
        self.compare_label.pack(fill='x', pady=(12, 9))
        SoftButton(left.body, 'Xuất kết quả ra CSV', self.export_csv,
                   bg='#E8F5EF', fg=C['mint_ink'], hover='#D6EBE2',
                   outlined=True, height=42).pack(fill='x')
        self._label(left.body, 'Chú thích bảng:  GA = hồng  •  ACO = tím  •  Cả hai = xanh',
                    8, color=C['muted']).pack(anchor='w', pady=(9, 0))

        self._header(right.body, '04   TRỰC QUAN', 'Biểu đồ hội tụ')
        self.figure = Figure(figsize=(5, 3.6), dpi=100, facecolor=C['paper'])
        self.ax = self.figure.add_subplot(111)
        self.canvas = FigureCanvasTkAgg(self.figure, master=right.body)
        widget = self.canvas.get_tk_widget()
        widget.configure(bg=C['paper'], highlightthickness=0, bd=0, height=324)
        widget.pack(fill='both', expand=True)
        self._plot_style()
        self.canvas.draw_idle()

    def _plot_style(self):
        self.figure.set_facecolor(C['paper'])
        self.ax.set_facecolor(C['paper'])
        self.ax.set_title('Giá trị tốt nhất theo vòng lặp', color=C['ink'], fontsize=11, pad=18)
        self.ax.set_xlabel('Thế hệ / Vòng lặp', color=C['muted'], fontsize=9)
        self.ax.set_ylabel('Tổng giá trị', color=C['muted'], fontsize=9)
        self.ax.tick_params(colors=C['muted'], labelsize=8, length=0)
        for spine in self.ax.spines.values():
            spine.set_color('#F0E4EE')
        self.ax.grid(color='#F5E9F0', linewidth=1)
        self.figure.tight_layout(pad=2.1)

    def _on_capacity_change(self, *_):
        if self.results and not self.running:
            self._reset_results('Sức chứa đã thay đổi. Hãy chạy lại để cập nhật kết quả.')

    def _reset_results(self, note=None):
        self.results.clear()
        self.dp_reference = None
        self.batch_entries = []
        self.batch_summary = {}
        if hasattr(self, 'compare_tree'):
            self.compare_tree.delete(*self.compare_tree.get_children())
            self.chosen_tree.delete(*self.chosen_tree.get_children())
            self.batch_tree.delete(*self.batch_tree.get_children())
            self.dp_label.configure(text='DP: Chưa tính; chạy thuật toán để đối chiếu.')
            self.batch_info.configure(text='Chưa chạy thực nghiệm lặp lại.')
            self.chosen_info.configure(text='Chạy thuật toán để xem danh sách.')
            for name in ('GA', 'ACO'):
                self.usage_bars[name].set_percentage(0)
                self.usage_labels[name].configure(text='—')
        for card in self.cards.values():
            card['value'].configure(text='—')
            card['detail'].configure(text='Chưa chạy thuật toán')
        self.compare_label.configure(text=note or 'Chạy cả hai thuật toán để xem so sánh.')
        self.ax.clear()
        self._plot_style()
        self.canvas.draw_idle()
        for iid in self.tree.get_children():
            self.tree.item(iid, tags=())

    def refresh(self):
        self.tree.delete(*self.tree.get_children())
        for i, (name, weight, value) in enumerate(self.items):
            self.tree.insert('', 'end', iid=str(i),
                             values=(i+1, name, f'{weight:g}', f'{value:g}',
                                     f'{value/weight:.2f}' if weight else '—'))
        self.count_label.configure(text=f'{len(self.items)} vật phẩm hiện tại')
        weight_total = sum(item[1] for item in self.items)
        value_total = sum(item[2] for item in self.items)
        self.totals_label.configure(text=(f'Tổng: {len(self.items)} món   •   '
                                          f'Khối lượng: {weight_total:g} kg   •   '
                                          f'Giá trị: {value_total:g}'))
        self._reset_results()

    def _block_tree_separator(self, event):
        # ttk.Treeview allows resizing heading separators by default.
        if self.tree.identify_region(event.x, event.y) == 'separator':
            return 'break'
        return None

    def _remember(self, description):
        # Save up to 20 editable states; Undo restores items AND capacity.
        if self.running:
            return
        selected = tuple(int(i) for i in self.tree.selection())
        self.undo_stack.append((list(self.items), self.capacity.get(),
                                description, selected))
        if len(self.undo_stack) > 20:
            self.undo_stack.pop(0)
        self.undo_button.set_enabled(True)

    def undo(self):
        if self.running or not self.undo_stack:
            return
        old_items, old_capacity, description, selected = self.undo_stack.pop()
        self.items = old_items
        self.capacity.set(old_capacity)
        self.refresh()
        recover = [str(i) for i in selected if 0 <= i < len(self.items)]
        if recover:
            self.tree.selection_set(recover)
            self.tree.see(recover[0])
        self.undo_button.set_enabled(bool(self.undo_stack))
        self.status.set(f'Đã hoàn tác: {description}  ·  Ctrl+Z để hoàn tác tiếp')

    def _undo_hotkey(self, event):
        if self.running:
            return 'break'
        # Do not undo a dataset operation when the user is typing in an input.
        if isinstance(event.widget, (tk.Entry, ttk.Entry, ttk.Combobox)):
            return None
        if self.undo_stack:
            self.undo()
            return 'break'
        return None

    def item_dialog(self, index=None):
        if self.running:
            return
        dialog = tk.Toplevel(self)
        dialog.title('Sửa vật phẩm' if index is not None else 'Thêm vật phẩm')
        dialog.geometry('390x300')
        dialog.configure(bg=C['bg'])
        dialog.transient(self)
        dialog.grab_set()
        box = RoundedPanel(dialog, padding=22)
        box.pack(fill='both', expand=True, padx=14, pady=14)
        inner = box.body
        self._label(inner, 'Thông tin vật phẩm', 15, True).pack(anchor='w', pady=(0, 12))
        defaults = self.items[index] if index is not None else (f'Item {len(self.items)+1}', 1, 1)
        fields = []
        for label, value in zip(('Tên vật phẩm', 'Khối lượng', 'Giá trị'), defaults):
            row = tk.Frame(inner, bg=C['paper'])
            row.pack(fill='x', pady=3)
            self._label(row, label, 9, color=C['muted']).pack(side='left')
            var = tk.StringVar(value=str(value))
            SoftEntry(row, var, width=160, height=38).pack(side='right')
            fields.append(var)

        def save():
            try:
                name = fields[0].get().strip()
                weight, value = float(fields[1].get()), float(fields[2].get())
                if (not name or not math.isfinite(weight) or not math.isfinite(value)
                        or weight <= 0 or value < 0):
                    raise ValueError('Tên không được trống, khối lượng > 0, giá trị >= 0.')
                self._remember('thêm vật phẩm' if index is None else 'sửa vật phẩm')
                if index is None:
                    self.items.append((name, weight, value))
                else:
                    self.items[index] = (name, weight, value)
                self.refresh()
                dialog.destroy()
            except ValueError as exc:
                messagebox.showerror('Dữ liệu không hợp lệ', str(exc), parent=dialog)

        SoftButton(inner, 'Lưu vật phẩm', save, bg=C['pink'],
                   hover=C['pink_dark'], height=40).pack(fill='x', pady=(13, 0))
        self.wait_window(dialog)

    def add_item(self):
        self.item_dialog()

    def edit_item(self, event=None):
        selection = self.tree.selection()
        if selection:
            self.item_dialog(int(selection[0]))

    def remove_item(self):
        if self.running:
            return
        selected = {int(i) for i in self.tree.selection()}
        if not selected:
            messagebox.showinfo('Chọn món', 'Hãy chọn một hoặc nhiều dòng trong bảng để xóa.')
            return
        names = [self.items[i][0] for i in sorted(selected)]
        if len(names) == 1:
            prompt = f'Bạn có chắc muốn xóa vật phẩm "{names[0]}" không?'
        else:
            examples = ', '.join(names[:3])
            suffix = ', ...' if len(names) > 3 else ''
            prompt = f'Bạn có chắc muốn xóa {len(names)} vật phẩm?\n\n{examples}{suffix}'
        prompt += '\n\nCó thể bấm Undo hoặc Ctrl+Z để hoàn tác.'
        if not messagebox.askyesno('Xác nhận xóa vật phẩm', prompt,
                                   icon='warning', parent=self):
            self.status.set('Đã hủy thao tác xóa; dữ liệu được giữ nguyên.')
            return
        self._remember(f'xóa {len(selected)} vật phẩm')
        self.items = [item for i, item in enumerate(self.items) if i not in selected]
        self.refresh()
        self.status.set(f'Đã xóa {len(selected)} vật phẩm. Bấm Undo để khôi phục.')

    def random_items(self, n, remember=True):
        if self.running:
            return
        seed = {10: 1, 50: 2, 200: 3}.get(n, 42)
        # Generate successfully first, then save the previous state.
        new_items, capacity = data.generate_dataset(n, seed=seed)
        if remember:
            self._remember(f'tạo dữ liệu mẫu {n} món')
        self.items = new_items
        self.capacity.set(str(capacity))
        self.refresh()
        self.status.set(f'Đã tạo bộ dữ liệu {n} món  ·  seed = {seed}')

    def load_csv(self):
        if self.running:
            return
        filename = filedialog.askopenfilename(title='Mở bộ dữ liệu',
                                              filetypes=[('CSV', '*.csv')])
        if not filename:
            return
        try:
            items, capacity = data.load_csv(filename)
            if not items:
                raise ValueError('Tệp CSV không chứa vật phẩm.')
            self._remember('mở tệp CSV ' + Path(filename).name)
            self.items = items
            if capacity is not None:
                self.capacity.set(str(capacity))
            self.refresh()
            self.status.set(f'Đã mở {Path(filename).name} ({len(items)} món)')
        except Exception as exc:
            messagebox.showerror('Không mở được CSV', str(exc))

    @staticmethod
    def normalize_aco(result, items):
        # Support old TV2 ACO outputs and a future unified result format.
        if 'best_solution' in result and isinstance(result.get('history'), list):
            return result
        bits = result['solution']
        entries = [
            {'generation': i+1, 'best_fitness': value,
             'average_fitness': result['history']['avg'][i],
             'best_valid_value': value}
            for i, value in enumerate(result['history']['best'])
        ]
        return {
            'best_solution': bits,
            'selected_items': [
                {'index': i, 'name': name, 'weight': weight, 'value': value}
                for i, ((name, weight, value), bit) in enumerate(zip(items, bits)) if bit
            ],
            'total_value': result['value'],
            'total_weight': result['weight'],
            'runtime': result['time'],
            'history': entries,
        }

    def _params(self):
        integer_keys = ['population_size', 'generations', 'tournament_size',
                        'elite_size', 'n_ants', 'n_iterations']
        number_keys = ['crossover_rate', 'mutation_rate', 'penalty', 'alpha',
                       'beta', 'rho', 'q', 'tau0', 'tau_min']
        p = {k: int(self.vars[k].get()) for k in integer_keys}
        p.update({k: float(self.vars[k].get()) for k in number_keys})
        if any(p[k] < 1 for k in integer_keys) or p['population_size'] < 2:
            raise ValueError('Số lượng phải >= 1, kích thước quần thể GA >= 2.')
        if (not 0 <= p['mutation_rate'] <= 1 or not 0 <= p['crossover_rate'] <= 1
                or not 0 < p['rho'] < 1):
            raise ValueError('Tỉ lệ đột biến/lai ghép thuộc [0,1], rho thuộc (0,1).')
        if (any(not math.isfinite(x) for x in p.values())
                or any(p[k] < 0 for k in ('penalty', 'alpha', 'beta', 'q'))
                or any(p[k] <= 0 for k in ('tau0', 'tau_min'))):
            raise ValueError('Pheromone phải dương; alpha, beta, Q và penalty không âm.')

        def seed(key):
            value = self.vars[key].get().strip()
            return int(value) if value else None

        ga_params = {k: p[k] for k in ('population_size', 'generations',
                         'tournament_size', 'elite_size', 'crossover_rate',
                         'mutation_rate', 'penalty')}
        ga_params.update(selection=self.vars['selection'].get(),
                         crossover=self.vars['crossover'].get(),
                         elitism=self.vars['elitism'].get(), seed=seed('seed_ga'))
        aco_params = {k: p[k] for k in ('n_ants', 'n_iterations', 'alpha',
                          'beta', 'rho', 'q', 'tau0', 'tau_min')}
        aco_params['seed'] = seed('seed_aco')
        return ga_params, aco_params

    def run_mode(self, mode):
        if self.running:
            return
        try:
            capacity = float(self.capacity.get())
            if not math.isfinite(capacity) or capacity < 0 or not self.items:
                raise ValueError('Sức chứa phải >= 0, danh sách phải có ít nhất một món.')
            ga_params, aco_params = self._params()
        except Exception as exc:
            messagebox.showerror('Tham số không hợp lệ', str(exc))
            return
        self.running = True
        self._current_params = {'GA': dict(ga_params), 'ACO': dict(aco_params)}
        self._snapshot_items = list(self.items)
        self._snapshot_capacity = capacity
        self.status.set('Đang tính toán, vui lòng xem kết quả bên dưới...')
        for button in self.run_buttons:
            button.set_enabled(False)
        self.batch_button.set_enabled(False)
        self.worker_queue = queue.Queue()

        def worker():
            try:
                results = {}
                if mode in ('GA', 'Both'):
                    ga = importlib.import_module('ga')
                    results['GA'] = ga.solve(self._snapshot_items, capacity, ga_params)
                if mode in ('ACO', 'Both'):
                    aco = importlib.import_module('aco')
                    results['ACO'] = self.normalize_aco(
                        aco.solve(self._snapshot_items, capacity, aco_params),
                        self._snapshot_items)
                dp_info = analytics.reference_dp(self._snapshot_items, capacity)
                self.worker_queue.put(('ok', (results, dp_info)))
            except Exception as exc:
                self.worker_queue.put(('error', str(exc)))

        threading.Thread(target=worker, daemon=True).start()
        self.after(70, self._poll_worker)

    def _poll_worker(self):
        try:
            state, payload = self.worker_queue.get_nowait()
        except queue.Empty:
            if self.running:
                self.after(70, self._poll_worker)
            return
        if state == 'error':
            self._failed(payload)
        elif state == 'batch_progress':
            self.status.set(payload)
            self.after(70, self._poll_worker)
        elif state == 'batch_done':
            summaries, runs, dp_info = payload
            self._show_batch(summaries, runs, dp_info)
        else:
            results, dp_info = payload
            self._show_results(results, self._snapshot_capacity, dp_info)

    def _failed(self, error):
        self.running = False
        for button in self.run_buttons:
            button.set_enabled(True)
        self.batch_button.set_enabled(True)
        self.status.set('Lỗi: ' + error)
        messagebox.showerror('Không thể chạy thuật toán', error)

    def _show_results(self, results, capacity, dp_info=None):
        try:
            if self.items != self._snapshot_items or float(self.capacity.get()) != capacity:
                raise ValueError('Dữ liệu đã thay đổi trong khi thuật toán chạy.')
            for name, result in results.items():
                bits = result['best_solution']
                if len(bits) != len(self.items) or any(x not in (0, 1) for x in bits):
                    raise ValueError(f'{name}: nghiệm nhị phân không đúng cấu trúc.')
                total_weight = sum(w for bit, (_, w, _) in zip(bits, self.items) if bit)
                total_value = sum(v for bit, (_, _, v) in zip(bits, self.items) if bit)
                if (total_weight > capacity + 1e-8
                        or abs(total_weight - result['total_weight']) > 1e-6
                        or abs(total_value - result['total_value']) > 1e-6):
                    raise ValueError(f'{name}: kết quả không nhất quán với vật phẩm.')
            self.results = results
            self.ax.clear()
            self._plot_style()
            palette = {'GA': C['pink'], 'ACO': C['lavender']}
            for name, result in results.items():
                hist = result.get('history', [])
                values = []
                for item in hist:
                    if isinstance(item, dict):
                        value = next((item[k] for k in (
                            'best_valid_value', 'best_so_far', 'global_best',
                            'best_value', 'best_fitness') if k in item), None)
                    else:
                        value = item if isinstance(item, (int, float)) else None
                    if value is not None:
                        values.append(float(value))
                running_best = []
                for v in values:
                    running_best.append(max(v, running_best[-1] if running_best else 0))
                if running_best:
                    self.ax.plot(range(1, len(running_best)+1), running_best,
                                 label=name, linewidth=2.7, color=palette[name])
                n_chosen = sum(result['best_solution'])
                card = self.cards[name]
                card['value'].configure(text=f"{result['total_value']:g}")
                preview = ''.join(str(bit) for bit in result['best_solution'][:35])
                if len(self.items) > 35:
                    preview += '...'
                card['detail'].configure(text=(
                    f"Khối lượng: {result['total_weight']:g}/{capacity:g} kg\n"
                    f"Thời gian: {result['runtime']:.4f} giây\n"
                    f"Đã chọn: {n_chosen}/{len(self.items)} món\n"
                    f"Nghiệm: {preview}"))
            for name in ('GA', 'ACO'):
                if name not in results:
                    self.cards[name]['value'].configure(text='—')
                    self.cards[name]['detail'].configure(text='Chưa chạy thuật toán')
            if self.ax.lines:
                leg = self.ax.legend(loc='lower right', facecolor='white',
                                     edgecolor='#F4DFEA', fontsize=9)
                for label in leg.get_texts():
                    label.set_color(C['ink'])
            self.canvas.draw_idle()
            if len(results) == 2:
                ga, aco = results['GA'], results['ACO']
                val_ga, val_aco = ga['total_value'], aco['total_value']
                if abs(val_ga-val_aco) <= 1e-9:
                    verdict = 'Hai thuật toán tìm được giá trị bằng nhau.'
                else:
                    winner = 'GA' if val_ga > val_aco else 'ACO'
                    verdict = f'{winner} tìm được giá trị lớn hơn trong lần chạy này.'
                self.compare_label.configure(text=(
                    f"{verdict}\nGA: {val_ga:g} ({ga['runtime']:.4f}s)    |    "
                    f"ACO: {val_aco:g} ({aco['runtime']:.4f}s)"))
            else:
                self.compare_label.configure(text='Đã hoàn thành: ' + next(iter(results)))
            ga_bits = results.get('GA', {}).get('best_solution', [])
            aco_bits = results.get('ACO', {}).get('best_solution', [])
            for i in range(len(self.items)):
                a = bool(i < len(ga_bits) and ga_bits[i])
                b = bool(i < len(aco_bits) and aco_bits[i])
                tag = 'both' if a and b else 'ga' if a else 'aco' if b else ''
                self.tree.item(str(i), tags=(tag,) if tag else ())
            self.dp_reference = dp_info
            self._refresh_insights(results, capacity, dp_info)
            self._append_single_history(results, capacity, dp_info)
            self.status.set('Hoàn tất! Xem mục so sánh và đối chiếu DP bên dưới.')
        except Exception as exc:
            self._failed(str(exc))
            return
        self.running = False
        for button in self.run_buttons:
            button.set_enabled(True)
        self.batch_button.set_enabled(True)

    def _make_table(self, parent, columns, height=7, scrollbar=True):
        wrapper = tk.Frame(parent, bg=C['paper'])
        wrapper.pack(fill='x', pady=(5, 8))
        tree = ttk.Treeview(wrapper, columns=[key for key, *_ in columns],
                            show='headings', style='Pink.Treeview', height=height)
        for key, title, width in columns:
            tree.heading(key, text=title)
            tree.column(key, width=width, minwidth=width, stretch=(key == 'name'),
                        anchor='w' if key == 'name' else 'center')
        tree.pack(side='left', fill='both', expand=True)
        if scrollbar:
            scroll = ttk.Scrollbar(wrapper, orient='vertical',
                                   style='Pink.Vertical.TScrollbar', command=tree.yview)
            scroll.pack(side='right', fill='y')
            tree.configure(yscrollcommand=scroll.set)
        for ev in ('<Button-1>', '<B1-Motion>'):
            tree.bind(ev, lambda e, t=tree: 'break'
                      if t.identify_region(e.x, e.y) == 'separator' else None, add='+')
        return tree

    def _build_insights(self):
        panel = RoundedPanel(self.content)
        panel.pack(fill='x', padx=21, pady=(0, 13))
        body = panel.body
        self._header(body, '05   PHÂN TÍCH CHI TIẾT',
                     'Sức chứa, chất lượng nghiệm và đối chiếu DP',
                     'DP là mốc tối ưu chính xác khi dữ liệu có khối lượng nguyên và đủ nhỏ.')
        boxes = tk.Frame(body, bg=C['paper'])
        boxes.pack(fill='x', pady=(3, 10))
        self.usage_bars, self.usage_labels = {}, {}
        for name, color in [('GA', C['pink']), ('ACO', C['lavender'])]:
            frame = tk.Frame(boxes, bg=C['paper'])
            frame.pack(side='left', fill='x', expand=True, padx=(0, 15))
            top = tk.Frame(frame, bg=C['paper'])
            top.pack(fill='x')
            self._label(top, f'{name} - Mức dùng sức chứa', 11, True).pack(side='left')
            label = self._label(top, '—', 10, True, color)
            label.pack(side='right')
            self.usage_labels[name] = label
            bar = UsageBar(frame, color)
            bar.pack(fill='x', pady=(6, 0))
            self.usage_bars[name] = bar
        self.dp_label = self._label(body, 'DP: Chưa tính; chạy thuật toán để đối chiếu.',
                                    11, True, C['pink_dark'], wraplength=1020,
                                    anchor='w', justify='left')
        self.dp_label.pack(fill='x', pady=(4, 9))
        self.compare_tree = self._make_table(body, [
            ('alg', 'Thuật toán', 110), ('value', 'Tổng giá trị', 130),
            ('weight', 'Khối lượng', 140), ('usage', 'Đã dùng túi', 140),
            ('count', 'Số món', 105), ('time', 'Thời gian (s)', 145),
            ('quality', 'Đạt tối ưu DP', 150),
        ], height=3)
        self._label(body, 'Danh sách vật phẩm được chọn', 14, True).pack(anchor='w', pady=(8, 5))
        filter_line = tk.Frame(body, bg=C['paper'])
        filter_line.pack(fill='x', pady=(0, 5))
        self._label(filter_line, 'Hiển thị:', 10, color=C['muted']).pack(side='left')
        self.item_filter = tk.StringVar(value='Đã chọn (GA hoặc ACO)')
        combo = ttk.Combobox(filter_line, textvariable=self.item_filter,
                             values=['Đã chọn (GA hoặc ACO)', 'Tất cả', 'GA chọn',
                                     'ACO chọn', 'Cả hai chọn', 'Chỉ GA chọn', 'Chỉ ACO chọn'],
                             state='readonly', style='Pink.TCombobox', width=25)
        combo.pack(side='left', padx=10)
        combo.bind('<<ComboboxSelected>>', lambda _e: self._refresh_selected())
        self.chosen_tree = self._make_table(body, [
            ('stt', 'STT', 66), ('name', 'Tên vật phẩm', 250),
            ('weight', 'Khối lượng', 115), ('value', 'Giá trị', 105),
            ('ga', 'GA chọn', 120), ('aco', 'ACO chọn', 120),
        ], height=8)
        self.chosen_info = self._label(body, 'Chạy thuật toán để xem danh sách.',
                                        10, color=C['muted'])
        self.chosen_info.pack(anchor='w', pady=(3, 0))

    def _refresh_insights(self, results, capacity, dp_info):
        self.compare_tree.delete(*self.compare_tree.get_children())
        optimum = dp_info.get('value') if dp_info and dp_info.get('status') == 'ok' else None
        if optimum is None:
            self.dp_label.configure(text='DP: Không khả dụng. ' +
                                     (dp_info.get('reason', 'Chưa chạy.') if dp_info else 'Chưa chạy.'))
        else:
            self.dp_label.configure(text=f'DP chính xác: {optimum:g}  |  Mốc 100% chất lượng nghiệm')
        for name in ('GA', 'ACO'):
            result = results.get(name)
            if result is None:
                self.usage_bars[name].set_percentage(0)
                self.usage_labels[name].configure(text='Chưa chạy')
                continue
            weight = float(result['total_weight'])
            ratio = (weight / capacity * 100.0) if capacity > 0 else 0.0
            self.usage_bars[name].set_percentage(ratio)
            self.usage_labels[name].configure(
                text=f'{weight:g}/{capacity:g} kg  •  {ratio:.1f}%')
            quality = analytics.quality_percent(float(result['total_value']), optimum)
            self.compare_tree.insert('', 'end', values=(
                name, f"{result['total_value']:g}", f'{weight:g} kg', f'{ratio:.1f}%',
                sum(result['best_solution']), f"{result['runtime']:.5f}",
                f'{quality:.2f}%' if quality is not None else '—'))
        self._refresh_selected()

    def _refresh_selected(self):
        self.chosen_tree.delete(*self.chosen_tree.get_children())
        ga = self.results.get('GA', {}).get('best_solution', [])
        aco = self.results.get('ACO', {}).get('best_solution', [])
        mode = self.item_filter.get()
        count = 0
        for i, (name, weight, value) in enumerate(self.items):
            a = bool(i < len(ga) and ga[i])
            b = bool(i < len(aco) and aco[i])
            accepted = {
                'Tất cả': True,
                'Đã chọn (GA hoặc ACO)': a or b,
                'GA chọn': a,
                'ACO chọn': b,
                'Cả hai chọn': a and b,
                'Chỉ GA chọn': a and not b,
                'Chỉ ACO chọn': b and not a,
            }.get(mode, a or b)
            if not accepted:
                continue
            self.chosen_tree.insert('', 'end', values=(
                i + 1, name, f'{weight:g}', f'{value:g}',
                'Có' if a else '—', 'Có' if b else '—'))
            count += 1
        self.chosen_info.configure(text=f'Đang hiển thị {count}/{len(self.items)} vật phẩm.')

    def _build_batch(self):
        panel = RoundedPanel(self.content)
        panel.pack(fill='x', padx=21, pady=(0, 13))
        body = panel.body
        self._header(body, '06   THỰC NGHIỆM',
                     'Chạy nhiều lần và thống kê độ ổn định',
                     'Mỗi lần dùng một seed khác nhau; thống kê theo cùng bộ dữ liệu.')
        controls = tk.Frame(body, bg=C['paper'])
        controls.pack(fill='x', pady=(3, 12))
        self._label(controls, 'Số lần chạy cho mỗi thuật toán', 11, True).pack(side='left')
        self.repeat_var = tk.StringVar(value='5')
        self.repeat_entry = SoftEntry(controls, self.repeat_var, width=85, height=42)
        self.repeat_entry.pack(side='left', padx=12)
        self.batch_button = SoftButton(controls, '▶  Chạy thực nghiệm GA + ACO',
                                       self.run_batch, bg=C['pink'],
                                       hover=C['pink_dark'], height=43, width=270)
        self.batch_button.pack(side='left', padx=8)
        SoftButton(controls, 'Xuất CSV thực nghiệm', self.export_batch,
                   bg=C['lavender_light'], fg='#73549F', outlined=True,
                   hover='#EBE0FC', height=43, width=190).pack(side='left', padx=7)
        self.batch_info = self._label(body, 'Chưa chạy thực nghiệm lặp lại.', 10,
                                     color=C['muted'], wraplength=900, anchor='w',
                                     justify='left')
        self.batch_info.pack(fill='x', pady=(0, 8))
        self.batch_tree = self._make_table(body, [
            ('alg', 'Thuật toán', 105), ('count', 'Số lần', 86),
            ('best', 'Tốt nhất', 115), ('avg', 'Trung bình', 125),
            ('worst', 'Kém nhất', 120), ('std', 'Độ lệch chuẩn', 160),
            ('time', 'TG trung bình (s)', 155), ('quality', 'Chất lượng / DP', 160),
        ], height=3)

    def run_batch(self):
        if self.running:
            return
        try:
            repeats = int(self.repeat_var.get())
            if not 1 <= repeats <= 30:
                raise ValueError('Số lần chạy phải từ 1 đến 30.')
            capacity = float(self.capacity.get())
            if not math.isfinite(capacity) or capacity < 0 or not self.items:
                raise ValueError('Sức chứa phải >= 0 và cần ít nhất một vật phẩm.')
            ga_params, aco_params = self._params()
        except Exception as exc:
            messagebox.showerror('Không thể chạy thực nghiệm', str(exc))
            return
        self.running = True
        self._snapshot_items = list(self.items)
        self._snapshot_capacity = capacity
        self._current_params = {'GA': dict(ga_params), 'ACO': dict(aco_params)}
        self.worker_queue = queue.Queue()
        for btn in self.run_buttons:
            btn.set_enabled(False)
        self.batch_button.set_enabled(False)
        self.batch_info.configure(text=f'Đang thực nghiệm {repeats} lần mỗi thuật toán...')
        self.status.set('Đang chạy thực nghiệm lặp lại...')

        def worker():
            try:
                modules = {'GA': importlib.import_module('ga'),
                           'ACO': importlib.import_module('aco')}
                dp_info = analytics.reference_dp(self._snapshot_items, capacity)
                optimum = dp_info.get('value') if dp_info['status'] == 'ok' else None
                runs = []
                grouped = {'GA': [], 'ACO': []}
                for name in ('GA', 'ACO'):
                    base = self._current_params[name]
                    for i in range(repeats):
                        params = dict(base)
                        params['seed'] = (base['seed'] if base['seed'] is not None else 42) + i
                        raw = modules[name].solve(self._snapshot_items, capacity, params)
                        result = (raw if name == 'GA'
                                  else self.normalize_aco(raw, self._snapshot_items))
                        if len(result['best_solution']) != len(self._snapshot_items):
                            raise ValueError(f'{name}: số bit nghiệm không hợp lệ.')
                        grouped[name].append(result)
                        runs.append((name, result, params))
                        self.worker_queue.put(('batch_progress',
                            f'Đang chạy {name}: {i+1}/{repeats} lần...'))
                summaries = {name: analytics.summarize_runs(values, optimum)
                             for name, values in grouped.items()}
                self.worker_queue.put(('batch_done', (summaries, runs, dp_info)))
            except Exception as exc:
                self.worker_queue.put(('error', str(exc)))

        threading.Thread(target=worker, daemon=True).start()
        self.after(70, self._poll_worker)

    def _show_batch(self, summaries, runs, dp_info):
        try:
            if self.items != self._snapshot_items or float(self.capacity.get()) != self._snapshot_capacity:
                raise ValueError('Dữ liệu thay đổi trong lúc chạy thực nghiệm.')
            self.batch_summary, self.batch_entries = summaries, runs
            self.batch_tree.delete(*self.batch_tree.get_children())
            optimum = dp_info.get('value') if dp_info.get('status') == 'ok' else None
            if optimum is None:
                self.dp_label.configure(text='DP: Không khả dụng. ' + dp_info.get('reason', ''))
            else:
                self.dp_label.configure(text=f'DP chính xác: {optimum:g}  |  Mốc 100% chất lượng nghiệm')
            records = []
            for name in ('GA', 'ACO'):
                s = summaries[name]
                quality = s.get('mean_quality')
                quality_text = (f'{quality:.2f}% ({s["optimal_hits"]}/{s["count"]} đạt tối ưu)'
                                if quality is not None else 'Không có DP')
                self.batch_tree.insert('', 'end', values=(
                    name, s['count'], f'{s["max_value"]:g}', f'{s["mean_value"]:.3f}',
                    f'{s["min_value"]:g}', f'{s["std_value"]:.3f}',
                    f'{s["mean_runtime"]:.5f}', quality_text))
            for name, result, params in runs:
                records.append(analytics.make_record(name, result, self._snapshot_items,
                               self._snapshot_capacity, params['seed'], params,
                               kind='lap_lai', dp_value=optimum))
            self._save_records(records)
            a, b = summaries['GA'], summaries['ACO']
            faster = 'GA' if a['mean_runtime'] < b['mean_runtime'] else 'ACO'
            better = 'GA' if a['mean_value'] > b['mean_value'] else 'ACO' if a['mean_value'] < b['mean_value'] else 'Bằng nhau'
            self.batch_info.configure(text=(
                f'Giá trị trung bình cao hơn: {better}. Thời gian trung bình nhanh hơn: {faster}.  '
                f'Số lần chạy: {a["count"]}/thuật toán. ' +
                ('Có mốc tối ưu DP.' if optimum is not None else 'DP không khả dụng với bộ dữ liệu này.')))
            self.dp_reference = dp_info
            self.status.set('Đã hoàn thành thực nghiệm; cuộn xuống xem lịch sử đã lưu.')
        except Exception as exc:
            self._failed(str(exc))
            return
        self.running = False
        for btn in self.run_buttons:
            btn.set_enabled(True)
        self.batch_button.set_enabled(True)

    def export_batch(self):
        if not self.batch_entries:
            messagebox.showinfo('Chưa có thực nghiệm', 'Hãy bấm Chạy thực nghiệm trước.')
            return
        path = filedialog.asksaveasfilename(title='Xuất kết quả thực nghiệm',
                                            defaultextension='.csv',
                                            filetypes=[('CSV', '*.csv')])
        if not path:
            return
        try:
            with open(path, 'w', newline='', encoding='utf-8-sig') as f:
                writer = csv.writer(f)
                writer.writerow(['algorithm','seed','total_value','total_weight',
                                 'runtime_seconds','selected_items_count'])
                for name, result, params in self.batch_entries:
                    writer.writerow([name, params['seed'], result['total_value'],
                                     result['total_weight'], result['runtime'],
                                     sum(result['best_solution'])])
            self.status.set('Đã xuất thực nghiệm: ' + Path(path).name)
        except Exception as exc:
            messagebox.showerror('Không thể xuất CSV', str(exc))

    def _build_history(self):
        panel = RoundedPanel(self.content)
        panel.pack(fill='x', padx=21, pady=(0, 26))
        body = panel.body
        self._header(body, '07   LỊCH SỬ', 'Lịch sử chạy thuật toán',
                     'Tự lưu các lần chạy để có thể đối chiếu và xuất báo cáo.')
        control = tk.Frame(body, bg=C['paper'])
        control.pack(fill='x')
        SoftButton(control, 'Làm mới lịch sử', self.refresh_history,
                   bg=C['pink_light'], fg=C['pink_dark'], outlined=True,
                   hover='#FDE0EE', height=39, width=150).pack(side='left', padx=(0, 8))
        SoftButton(control, 'Xuất toàn bộ lịch sử CSV', self.export_history,
                   bg=C['lavender_light'], fg='#70519B', outlined=True,
                   hover='#E9DFFF', height=39, width=210).pack(side='left')
        self.history_info = self._label(body, '', 9, color=C['muted'],
                                        wraplength=960, justify='left', anchor='w')
        self.history_info.pack(fill='x', pady=(10, 4))
        self.history_tree = self._make_table(body, [
            ('timestamp', 'Thời gian', 192), ('kind', 'Loại chạy', 125),
            ('alg', 'Thuật toán', 115), ('items', 'Số món', 88),
            ('seed', 'Seed', 88), ('value', 'Giá trị', 120),
            ('weight', 'Khối lượng', 120), ('runtime', 'TG (s)', 120),
        ], height=7)
        self.refresh_history()

    def _append_single_history(self, results, capacity, dp_info):
        optimum = dp_info.get('value') if dp_info and dp_info.get('status') == 'ok' else None
        records = []
        for name, result in results.items():
            params = self._current_params[name]
            records.append(analytics.make_record(
                name, result, self._snapshot_items, capacity,
                params['seed'], params, kind='don', dp_value=optimum))
        self._save_records(records)

    def _save_records(self, records):
        try:
            analytics.append_history(records)
            self.refresh_history()
        except OSError as exc:
            self.status.set('Kết quả đã tính nhưng lưu lịch sử thất bại: ' + str(exc))

    def refresh_history(self):
        try:
            records = analytics.read_history()
        except OSError as exc:
            messagebox.showerror('Không đọc được lịch sử', str(exc))
            return
        self.history_tree.delete(*self.history_tree.get_children())
        for record in reversed(records[-50:]):
            self.history_tree.insert('', 'end', values=(
                record.get('timestamp','')[:19].replace('T', ' '),
                'Lặp lại' if record.get('kind') == 'lap_lai' else 'Đơn',
                record.get('algorithm',''), record.get('item_count',''),
                record.get('seed',''), f"{record.get('total_value', 0):g}",
                f"{record.get('total_weight', 0):g}",
                f"{record.get('runtime', 0):.5f}"))
        self.history_info.configure(text=(
            f'Đã lưu {len(records)} lượt chạy. Hiển thị 50 lượt gần nhất. '
            f'Đường dẫn: {analytics.HISTORY_FILE}'))

    def export_history(self):
        rows = analytics.read_history()
        if not rows:
            messagebox.showinfo('Chưa có dữ liệu', 'Chưa có lượt chạy nào được lưu.')
            return
        path = filedialog.asksaveasfilename(title='Xuất lịch sử CSV',
                                            defaultextension='.csv',
                                            filetypes=[('CSV', '*.csv')])
        if not path:
            return
        try:
            analytics.write_history_csv(path, rows)
            self.status.set('Đã xuất lịch sử: ' + Path(path).name)
        except OSError as exc:
            messagebox.showerror('Không thể xuất CSV', str(exc))

    def export_csv(self):
        if not self.results:
            messagebox.showinfo('Chưa có kết quả', 'Vui lòng chạy thuật toán trước.')
            return
        filename = filedialog.asksaveasfilename(title='Xuất kết quả', defaultextension='.csv',
                                                filetypes=[('CSV', '*.csv')])
        if not filename:
            return
        try:
            with open(filename, 'w', newline='', encoding='utf-8-sig') as f:
                writer = csv.writer(f)
                writer.writerow(['algorithm', 'total_value', 'total_weight',
                                 'runtime_seconds', 'selected_items'])
                for name, result in self.results.items():
                    chosen = '; '.join(self.items[i][0] for i, bit in
                                       enumerate(result['best_solution']) if bit)
                    writer.writerow([name, result['total_value'],
                                     result['total_weight'], result['runtime'], chosen])
            self.status.set('Đã lưu CSV: ' + Path(filename).name)
        except Exception as exc:
            messagebox.showerror('Không thể xuất CSV', str(exc))


if __name__ == '__main__':
    KnapsackApp().mainloop()
