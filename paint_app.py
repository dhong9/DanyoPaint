import tkinter as tk
from tkinter import colorchooser, filedialog
from PIL import Image, ImageColor, ImageDraw, ImageTk

class ToolTip:
    def __init__(self, widget, text, delay=300):
        self.widget = widget
        self.text = text
        self.delay = delay
        self.tip_window = None
        self.after_id = None

        widget.bind("<Enter>", self._schedule, add="+")
        widget.bind("<Leave>", self._hide, add="+")
        widget.bind("<ButtonPress>", self._hide, add="+")

    def _schedule(self, _event=None):
        self._cancel()
        self.after_id = self.widget.after(self.delay, self._show)

    def _cancel(self):
        if self.after_id is not None:
            self.widget.after_cancel(self.after_id)
            self.after_id = None

    def _show(self):
        if self.tip_window is not None:
            return

        self.tip_window = tk.Toplevel(self.widget)
        self.tip_window.wm_overrideredirect(True)

        label = tk.Label(
            self.tip_window,
            text=self.text,
            bg="#ffffe0",
            fg="#000000",
            relief=tk.SOLID,
            borderwidth=1,
            font=("Segoe UI", 9),
            padx=6,
            pady=2,
        )
        label.pack()
        self.tip_window.update_idletasks()

        screen_w = self.widget.winfo_screenwidth()
        screen_h = self.widget.winfo_screenheight()
        tip_w = self.tip_window.winfo_reqwidth()
        tip_h = self.tip_window.winfo_reqheight()

        x = max(0, min(self.widget.winfo_rootx() + 8, screen_w - tip_w - 4))
        y = max(0, min(self.widget.winfo_rooty() + self.widget.winfo_height() + 4, screen_h - tip_h - 4))

        self.tip_window.wm_geometry(f"+{x}+{y}")
        self.tip_window.lift()

    def _hide(self, _event=None):
        self._cancel()
        if self.tip_window is not None:
            self.tip_window.destroy()
            self.tip_window = None

class SimplePaintApp:
    SHAPES = [
        ("rectangle", "Rectangle"),
        ("oval", "Oval"),
        ("triangle", "Triangle"),
        ("diamond", "Diamond"),
    ]

    def __init__(self, root):
        self.root = root
        self.root.title("Simple Desktop Paint")

        self.width = 900
        self.height = 600
        self.bg_color = "white"
        self.brush_color = "black"
        self.fill_color = "#93c5fd"
        self.fill_shapes = False
        self.brush_size = 5
        self.tool = "brush"
        self.current_shape = "rectangle"

        self.start_x = None
        self.start_y = None
        self.preview_id = None
        self.icons = {}
        self.tool_buttons = {}

        # Undo / Redo state
        self.undo_stack = []
        self.redo_stack = []
        self.max_history = 30
        self.canvas_photo = None

        # Off-screen Pillow image for clean PNG/JPEG export
        self.image = Image.new("RGB", (self.width, self.height), self.bg_color)
        self.draw = ImageDraw.Draw(self.image)

        self._build_icons()
        self._build_toolbar()
        self._build_canvas()
        self._bind_shortcuts()
        self.set_tool(self.tool)

    def _bind_shortcuts(self):
        self.root.bind("<Control-z>", self.undo)
        self.root.bind("<Control-Z>", self.undo)
        self.root.bind("<Control-y>", self.redo)
        self.root.bind("<Control-Y>", self.redo)
        self.root.bind("<Control-Shift-Z>", self.redo)
        self.root.bind("<Control-Shift-z>", self.redo)

    def _make_icon(self, name, size=24):
        img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        fg = "#222222"

        if name == "brush":
            d.line([(5, 19), (18, 6)], fill=fg, width=3)
            d.ellipse([(3, 17), (8, 22)], fill=fg)
        elif name == "eraser":
            d.polygon([(6, 15), (14, 7), (20, 13), (12, 21)], outline=fg, fill="#f2a6a6")
        elif name == "fill":
            d.polygon([(5, 12), (12, 5), (18, 11), (11, 18)], outline=fg, fill="#93c5fd")
            d.arc([(8, 3), (15, 10)], start=180, end=0, fill=fg, width=2)
            d.polygon([(19, 14), (17, 19), (21, 19)], fill="#3b82f6")
        elif name == "line":
            d.line([(4, 20), (20, 4)], fill=fg, width=2)
        elif name == "rectangle":
            d.rectangle([(4, 6), (20, 18)], outline=fg, width=2)
        elif name == "oval":
            d.ellipse([(4, 6), (20, 18)], outline=fg, width=2)
        elif name == "triangle":
            d.polygon([(12, 5), (4, 19), (20, 19)], outline=fg, width=2)
        elif name == "diamond":
            d.polygon([(12, 4), (20, 12), (12, 20), (4, 12)], outline=fg, width=2)
        elif name == "color":
            d.ellipse([(4, 4), (20, 20)], fill="#3b82f6", outline=fg, width=2)
        elif name == "undo":
            d.arc([(6, 8), (19, 19)], start=270, end=160, fill=fg, width=2)
            d.polygon([(5, 10), (10, 6), (10, 14)], fill=fg)
        elif name == "redo":
            d.arc([(5, 8), (18, 19)], start=20, end=270, fill=fg, width=2)
            d.polygon([(19, 10), (14, 6), (14, 14)], fill=fg)
        elif name == "clear":
            d.line([(6, 6), (18, 18)], fill="#dc2626", width=3)
            d.line([(18, 6), (6, 18)], fill="#dc2626", width=3)
        elif name == "save":
            d.rectangle([(4, 4), (20, 20)], outline=fg, width=2)
            d.rectangle([(7, 4), (17, 10)], fill=fg)
        elif name == "fill_toggle":
            d.rectangle([(4, 6), (20, 18)], outline=fg, width=2)
            d.rectangle([(6, 8), (18, 16)], fill="#93c5fd")
        elif name == "color":
            d.ellipse([(4, 4), (20, 20)], fill="#3b82f6", outline=fg, width=2)

        return ImageTk.PhotoImage(img, master=self.root)

    def _build_icons(self):
        names = [
            "brush", "eraser", "fill", "line", "rectangle", "oval",
            "triangle", "diamond", "fill_toggle", "color", "undo", "redo", "clear", "save"
        ]
        for name in names:
            self.icons[name] = self._make_icon(name)

    def _build_toolbar(self):
        toolbar = tk.Frame(self.root, bg="#f0f0f0", padx=6, pady=6)
        toolbar.pack(side=tk.TOP, fill=tk.X)

        tools = [
            ("brush", "Brush"),
            ("eraser", "Eraser"),
            ("fill", "Fill Bucket"),
            ("line", "Line"),
        ]

        for tool_name, tip_text in tools:
            btn = tk.Button(
                toolbar,
                image=self.icons[tool_name],
                command=lambda t=tool_name: self.set_tool(t),
                width=32,
                height=32,
                bg="#e8e8e8",
                activebackground="#d0d7de",
            )
            btn.pack(side=tk.LEFT, padx=2)
            ToolTip(btn, tip_text)
            self.tool_buttons[tool_name] = btn

        # Compact Shapes Dropdown Button
        self.shape_btn = tk.Button(
            toolbar,
            image=self.icons[self.current_shape],
            text="▾",
            compound=tk.RIGHT,
            command=self._open_shape_menu,
            width=44,
            height=32,
            bg="#e8e8e8",
            activebackground="#d0d7de",
        )
        self.shape_btn.pack(side=tk.LEFT, padx=2)
        self.shape_tooltip = ToolTip(self.shape_btn, "Shapes (Rectangle)")
        self.tool_buttons["shape"] = self.shape_btn

        # Shape Fill Toggle Button (right after self.shape_btn)
        self.fill_toggle_btn = tk.Button(
            toolbar,
            image=self.icons["fill_toggle"],
            command=self.toggle_shape_fill,
            width=32,
            height=32,
            bg="#e8e8e8",
            relief=tk.RAISED,
        )
        self.fill_toggle_btn.pack(side=tk.LEFT, padx=2)
        self.fill_toggle_tip = ToolTip(self.fill_toggle_btn, "Shape Fill: Off (Outline Only)")

        # Primary (Brush / Outline) Color Swatch
        self.color_swatch = tk.Label(
            toolbar, bg=self.brush_color, width=3, height=2, relief=tk.SUNKEN, borderwidth=1, cursor="hand2"
        )
        self.color_swatch.pack(side=tk.LEFT, padx=(10, 2))
        self.color_swatch.bind("<Button-1>", lambda _e: self.choose_color())
        ToolTip(self.color_swatch, "Outline / Brush Color (Click to Change)")

        # Secondary (Shape Fill) Color Swatch
        self.fill_swatch = tk.Label(
            toolbar, bg=self.fill_color, width=3, height=2, relief=tk.SUNKEN, borderwidth=1, cursor="hand2"
        )
        self.fill_swatch.pack(side=tk.LEFT, padx=2)
        self.fill_swatch.bind("<Button-1>", lambda _e: self.choose_fill_color())
        ToolTip(self.fill_swatch, "Shape Fill Color (Click to Change)")

        self.shape_menu = tk.Menu(self.root, tearoff=0)
        for shape_key, shape_label in self.SHAPES:
            self.shape_menu.add_command(
                label=f" {shape_label}",
                image=self.icons[shape_key],
                compound=tk.LEFT,
                command=lambda s=shape_key: self.set_tool(s),
            )

        color_btn = tk.Button(
            toolbar,
            image=self.icons["color"],
            command=self.choose_color,
            width=32,
            height=32,
            bg="#e8e8e8",
        )
        color_btn.pack(side=tk.LEFT, padx=(10, 2))
        ToolTip(color_btn, "Choose Color")

        self.color_swatch = tk.Label(
            toolbar, bg=self.brush_color, width=3, height=2, relief=tk.SUNKEN, borderwidth=1
        )
        self.color_swatch.pack(side=tk.LEFT, padx=2)
        ToolTip(self.color_swatch, "Active Color")

        tk.Label(toolbar, text="Size:", bg="#f0f0f0").pack(side=tk.LEFT, padx=(10, 2))
        self.size_scale = tk.Scale(
            toolbar,
            from_=1,
            to=40,
            orient=tk.HORIZONTAL,
            command=self.change_size,
            bg="#f0f0f0",
            length=110,
        )
        self.size_scale.set(self.brush_size)
        self.size_scale.pack(side=tk.LEFT)
        ToolTip(self.size_scale, "Brush Size (1–40 px)")

        undo_btn = tk.Button(
            toolbar,
            image=self.icons["undo"],
            command=self.undo,
            width=32,
            height=32,
            bg="#e8e8e8",
        )
        undo_btn.pack(side=tk.LEFT, padx=(10, 2))
        ToolTip(undo_btn, "Undo (Ctrl+Z)")

        redo_btn = tk.Button(
            toolbar,
            image=self.icons["redo"],
            command=self.redo,
            width=32,
            height=32,
            bg="#e8e8e8",
        )
        redo_btn.pack(side=tk.LEFT, padx=2)
        ToolTip(redo_btn, "Redo (Ctrl+Y)")

        clear_btn = tk.Button(
            toolbar,
            image=self.icons["clear"],
            command=self.clear_canvas,
            width=32,
            height=32,
            bg="#e8e8e8",
        )
        clear_btn.pack(side=tk.LEFT, padx=(10, 2))
        ToolTip(clear_btn, "Clear Canvas")

        save_btn = tk.Button(
            toolbar,
            image=self.icons["save"],
            command=self.save_image,
            width=32,
            height=32,
            bg="#e8e8e8",
        )
        save_btn.pack(side=tk.LEFT, padx=2)
        ToolTip(save_btn, "Save Image")

    def _open_shape_menu(self):
        x = self.shape_btn.winfo_rootx()
        y = self.shape_btn.winfo_rooty() + self.shape_btn.winfo_height()
        self.shape_menu.tk_popup(x, y)

    def _build_canvas(self):
        self.canvas = tk.Canvas(
            self.root,
            width=self.width,
            height=self.height,
            bg=self.bg_color,
            highlightthickness=0,
        )
        self.canvas.pack(fill=tk.BOTH, expand=True)

        self.canvas.bind("<ButtonPress-1>", self.on_press)
        self.canvas.bind("<B1-Motion>", self.on_drag)
        self.canvas.bind("<ButtonRelease-1>", self.on_release)

    def set_tool(self, tool_name):
        self.tool = tool_name
        shape_names = {s[0]: s[1] for s in self.SHAPES}
        is_shape = tool_name in shape_names

        if is_shape:
            self.current_shape = tool_name
            self.shape_btn.config(image=self.icons[tool_name])
            self.shape_tooltip.text = f"Shapes ({shape_names[tool_name]})"

        active_key = "shape" if is_shape else tool_name
        for name, btn in self.tool_buttons.items():
            if name == active_key:
                btn.config(relief=tk.SUNKEN, bg="#d0d7de")
            else:
                btn.config(relief=tk.RAISED, bg="#e8e8e8")

    def choose_color(self):
        _, color = colorchooser.askcolor(initialcolor=self.brush_color, title="Pick Color")
        if color:
            self.brush_color = color
            self.color_swatch.config(bg=color)
            if self.tool == "eraser":
                self.set_tool("brush")

    def change_size(self, value):
        self.brush_size = int(value)

    def _active_color(self):
        return self.bg_color if self.tool == "eraser" else self.brush_color

    def _save_state(self):
        self.undo_stack.append(self.image.copy())
        if len(self.undo_stack) > self.max_history:
            self.undo_stack.pop(0)
        self.redo_stack.clear()

    def _restore_image(self, img):
        self.image = img.copy()
        self.draw = ImageDraw.Draw(self.image)
        self.canvas.delete("all")
        self.canvas_photo = ImageTk.PhotoImage(self.image, master=self.root)
        self.canvas.create_image(0, 0, anchor=tk.NW, image=self.canvas_photo)

    def undo(self, _event=None):
        if not self.undo_stack:
            return
        self.redo_stack.append(self.image.copy())
        previous = self.undo_stack.pop()
        self._restore_image(previous)

    def redo(self, _event=None):
        if not self.redo_stack:
            return
        self.undo_stack.append(self.image.copy())
        next_img = self.redo_stack.pop()
        self._restore_image(next_img)
    
    def _flood_fill(self, x, y):
        if not (0 <= x < self.width and 0 <= y < self.height):
            return
        rgb = ImageColor.getrgb(self.brush_color)
        if self.image.getpixel((x, y)) == rgb:
            return
        ImageDraw.floodfill(self.image, (x, y), rgb, thresh=30)
        self._restore_image(self.image)

    def on_press(self, event):
        self._save_state()

        if self.tool == "fill":
            self._flood_fill(event.x, event.y)
            self.start_x = None
            self.start_y = None
            return

        self.start_x = event.x
        self.start_y = event.y

        if self.tool in ("brush", "eraser"):
            color = self._active_color()
            r = self.brush_size / 2
            self.canvas.create_oval(
                event.x - r, event.y - r, event.x + r, event.y + r,
                fill=color, outline=color
            )
            self.draw.ellipse(
                [event.x - r, event.y - r, event.x + r, event.y + r],
                fill=color, outline=color
            )

    def on_drag(self, event):
        if self.start_x is None or self.start_y is None:
            return

        if self.tool in ("brush", "eraser"):
            color = self._active_color()
            self.canvas.create_line(
                self.start_x,
                self.start_y,
                event.x,
                event.y,
                fill=color,
                width=self.brush_size,
                capstyle=tk.ROUND,
                smooth=True,
            )
            self.draw.line(
                [self.start_x, self.start_y, event.x, event.y],
                fill=color,
                width=self.brush_size,
            )
            self.start_x = event.x
            self.start_y = event.y
        else:
            self._draw_shape_preview(event.x, event.y)

    def on_release(self, event):
        if self.start_x is None or self.start_y is None:
            return

        shape_tools = {"line", "rectangle", "oval", "triangle", "diamond"}
        if self.tool in shape_tools:
            if self.preview_id is not None:
                self.canvas.delete(self.preview_id)
                self.preview_id = None
            self._commit_shape(self.start_x, self.start_y, event.x, event.y)

        self.start_x = None
        self.start_y = None

    def _shape_points(self, x0, y0, x1, y1):
        left, right = sorted([x0, x1])
        top, bottom = sorted([y0, y1])
        mid_x = (left + right) / 2
        mid_y = (top + bottom) / 2

        if self.tool == "triangle":
            return [(mid_x, top), (left, bottom), (right, bottom)]
        if self.tool == "diamond":
            return [(mid_x, top), (right, mid_y), (mid_x, bottom), (left, mid_y)]
        return []

    def _draw_shape_preview(self, x1, y1):
        if self.preview_id is not None:
            self.canvas.delete(self.preview_id)

        x0, y0 = self.start_x, self.start_y
        if self.tool == "line":
            self.preview_id = self.canvas.create_line(
                x0, y0, x1, y1, fill=self.brush_color, width=self.brush_size
            )
        elif self.tool == "rectangle":
            self.preview_id = self.canvas.create_rectangle(
                x0, y0, x1, y1, outline=self.brush_color, width=self.brush_size
            )
        elif self.tool == "oval":
            self.preview_id = self.canvas.create_oval(
                x0, y0, x1, y1, outline=self.brush_color, width=self.brush_size
            )
        elif self.tool in ("triangle", "diamond"):
            pts = self._shape_points(x0, y0, x1, y1)
            self.preview_id = self.canvas.create_polygon(
                pts, outline=self.brush_color, fill="", width=self.brush_size
            )

    def _commit_shape(self, x0, y0, x1, y1):
        if self.tool == "line":
            self.canvas.create_line(
                x0, y0, x1, y1, fill=self.brush_color, width=self.brush_size
            )
            self.draw.line([x0, y0, x1, y1], fill=self.brush_color, width=self.brush_size)
        elif self.tool == "rectangle":
            self.canvas.create_rectangle(
                x0, y0, x1, y1, outline=self.brush_color, width=self.brush_size
            )
            left, right = sorted([x0, x1])
            top, bottom = sorted([y0, y1])
            self.draw.rectangle(
                [left, top, right, bottom], outline=self.brush_color, width=self.brush_size
            )
        elif self.tool == "oval":
            self.canvas.create_oval(
                x0, y0, x1, y1, outline=self.brush_color, width=self.brush_size
            )
            left, right = sorted([x0, x1])
            top, bottom = sorted([y0, y1])
            self.draw.ellipse(
                [left, top, right, bottom], outline=self.brush_color, width=self.brush_size
            )
        elif self.tool in ("triangle", "diamond"):
            pts = self._shape_points(x0, y0, x1, y1)
            self.canvas.create_polygon(
                pts, outline=self.brush_color, fill="", width=self.brush_size
            )
            self.draw.polygon(pts, outline=self.brush_color, width=self.brush_size)
    
    def clear_canvas(self):
        self._save_state()
        self.canvas.delete("all")
        self.image = Image.new("RGB", (self.width, self.height), self.bg_color)
        self.draw = ImageDraw.Draw(self.image)

    def save_image(self):
        file_path = filedialog.asksaveasfilename(
            defaultextension=".png",
            filetypes=[("PNG files", "*.png"), ("JPEG files", "*.jpg;*.jpeg")],
        )
        if file_path:
            self.image.save(file_path)
    
    def choose_color(self):
        _, color = colorchooser.askcolor(initialcolor=self.brush_color, title="Pick Outline / Brush Color")
        if color:
            self.brush_color = color
            self.color_swatch.config(bg=color)
            if self.tool == "eraser":
                self.set_tool("brush")

    def choose_fill_color(self):
        _, color = colorchooser.askcolor(initialcolor=self.fill_color, title="Pick Shape Fill Color")
        if color:
            self.fill_color = color
            self.fill_swatch.config(bg=color)
            if not self.fill_shapes:
                self.toggle_shape_fill()

    def toggle_shape_fill(self):
        self.fill_shapes = not self.fill_shapes
        if self.fill_shapes:
            self.fill_toggle_btn.config(relief=tk.SUNKEN, bg="#d0d7de")
            self.fill_toggle_tip.text = "Shape Fill: On (Outline + Fill)"
        else:
            self.fill_toggle_btn.config(relief=tk.RAISED, bg="#e8e8e8")
            self.fill_toggle_tip.text = "Shape Fill: Off (Outline Only)"
    
    def _draw_shape_preview(self, x1, y1):
        if self.preview_id is not None:
            self.canvas.delete(self.preview_id)

        x0, y0 = self.start_x, self.start_y
        tk_fill = self.fill_color if self.fill_shapes else ""

        if self.tool == "line":
            self.preview_id = self.canvas.create_line(
                x0, y0, x1, y1, fill=self.brush_color, width=self.brush_size
            )
        elif self.tool == "rectangle":
            self.preview_id = self.canvas.create_rectangle(
                x0, y0, x1, y1, outline=self.brush_color, fill=tk_fill, width=self.brush_size
            )
        elif self.tool == "oval":
            self.preview_id = self.canvas.create_oval(
                x0, y0, x1, y1, outline=self.brush_color, fill=tk_fill, width=self.brush_size
            )
        elif self.tool in ("triangle", "diamond"):
            pts = self._shape_points(x0, y0, x1, y1)
            self.preview_id = self.canvas.create_polygon(
                pts, outline=self.brush_color, fill=tk_fill, width=self.brush_size
            )

    def _commit_shape(self, x0, y0, x1, y1):
        tk_fill = self.fill_color if self.fill_shapes else ""
        pil_fill = self.fill_color if self.fill_shapes else None

        if self.tool == "line":
            self.canvas.create_line(
                x0, y0, x1, y1, fill=self.brush_color, width=self.brush_size
            )
            self.draw.line([x0, y0, x1, y1], fill=self.brush_color, width=self.brush_size)
        elif self.tool == "rectangle":
            self.canvas.create_rectangle(
                x0, y0, x1, y1, outline=self.brush_color, fill=tk_fill, width=self.brush_size
            )
            left, right = sorted([x0, x1])
            top, bottom = sorted([y0, y1])
            self.draw.rectangle(
                [left, top, right, bottom], outline=self.brush_color, fill=pil_fill, width=self.brush_size
            )
        elif self.tool == "oval":
            self.canvas.create_oval(
                x0, y0, x1, y1, outline=self.brush_color, fill=tk_fill, width=self.brush_size
            )
            left, right = sorted([x0, x1])
            top, bottom = sorted([y0, y1])
            self.draw.ellipse(
                [left, top, right, bottom], outline=self.brush_color, fill=pil_fill, width=self.brush_size
            )
        elif self.tool in ("triangle", "diamond"):
            pts = self._shape_points(x0, y0, x1, y1)
            self.canvas.create_polygon(
                pts, outline=self.brush_color, fill=tk_fill, width=self.brush_size
            )
            self.draw.polygon(pts, outline=self.brush_color, fill=pil_fill, width=self.brush_size)

if __name__ == "__main__":
    root = tk.Tk()
    app = SimplePaintApp(root)
    root.mainloop()
