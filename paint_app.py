import tkinter as tk
from tkinter import colorchooser, filedialog
from PIL import Image, ImageDraw, ImageTk


class ToolTip:
    def __init__(self, widget, text, delay=400):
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
        x = self.widget.winfo_rootx() + 6
        y = self.widget.winfo_rooty() + self.widget.winfo_height() + 4

        self.tip_window = tk.Toplevel(self.widget)
        self.tip_window.wm_overrideredirect(True)
        self.tip_window.wm_geometry(f"+{x}+{y}")

        label = tk.Label(
            self.tip_window,
            text=self.text,
            bg="#222222",
            fg="#ffffff",
            font=("TkDefaultFont", 9),
            padx=6,
            pady=2,
        )
        label.pack()

    def _hide(self, _event=None):
        self._cancel()
        if self.tip_window is not None:
            self.tip_window.destroy()
            self.tip_window = None

class SimplePaintApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Simple Desktop Paint")

        self.width = 900
        self.height = 600
        self.bg_color = "white"
        self.brush_color = "black"
        self.brush_size = 5
        self.tool = "brush"

        self.start_x = None
        self.start_y = None
        self.preview_id = None
        self.icons = {}
        self.tool_buttons = {}

        # Off-screen Pillow image for clean PNG/JPEG export
        self.image = Image.new("RGB", (self.width, self.height), self.bg_color)
        self.draw = ImageDraw.Draw(self.image)

        self._build_icons()
        self._build_toolbar()
        self._build_canvas()
        self.set_tool(self.tool)
    
    def _make_icon(self, name, size=24):
        img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        fg = "#222222"

        if name == "brush":
            d.line([(5, 19), (18, 6)], fill=fg, width=3)
            d.ellipse([(3, 17), (8, 22)], fill=fg)
        elif name == "eraser":
            d.polygon([(6, 15), (14, 7), (20, 13), (12, 21)], outline=fg, fill="#f2a6a6")
        elif name == "line":
            d.line([(4, 20), (20, 4)], fill=fg, width=2)
        elif name == "rectangle":
            d.rectangle([(4, 6), (20, 18)], outline=fg, width=2)
        elif name == "oval":
            d.ellipse([(4, 6), (20, 18)], outline=fg, width=2)
        elif name == "color":
            d.ellipse([(4, 4), (20, 20)], fill="#3b82f6", outline=fg, width=2)
        elif name == "clear":
            d.line([(6, 6), (18, 18)], fill="#dc2626", width=3)
            d.line([(18, 6), (6, 18)], fill="#dc2626", width=3)
        elif name == "save":
            d.rectangle([(4, 4), (20, 20)], outline=fg, width=2)
            d.rectangle([(7, 4), (17, 10)], fill=fg)

        return ImageTk.PhotoImage(img, master=self.root)

    def _build_icons(self):
        names = ["brush", "eraser", "line", "rectangle", "oval", "color", "clear", "save"]
        for name in names:
            self.icons[name] = self._make_icon(name)
    
    def _build_toolbar(self):
        toolbar = tk.Frame(self.root, bg="#f0f0f0", padx=6, pady=6)
        toolbar.pack(side=tk.TOP, fill=tk.X)

        tools = [
            ("brush", "Brush"),
            ("eraser", "Eraser"),
            ("line", "Line"),
            ("rectangle", "Rectangle"),
            ("oval", "Oval"),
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
        for name, btn in self.tool_buttons.items():
            if name == tool_name:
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
    
    def on_press(self, event):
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

        if self.tool in ("line", "rectangle", "oval"):
            if self.preview_id is not None:
                self.canvas.delete(self.preview_id)
                self.preview_id = None
            self._commit_shape(self.start_x, self.start_y, event.x, event.y)

        self.start_x = None
        self.start_y = None
    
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

    def clear_canvas(self):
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


if __name__ == "__main__":
    root = tk.Tk()
    app = SimplePaintApp(root)
    root.mainloop()
