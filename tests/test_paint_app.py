import time
import tkinter as tk
from paint_app import SimplePaintApp, ToolTip

class DummyEvent:
    def __init__(self, x, y):
        self.x = x
        self.y = y


def test_app_initialization():
    root = tk.Tk()
    app = SimplePaintApp(root)
    assert app.tool == "brush"
    assert app.image.size == (900, 600)
    root.destroy()


def test_brush_and_clear():
    root = tk.Tk()
    app = SimplePaintApp(root)

    # Simulate a brush stroke at (100, 100) -> (150, 100)
    app.brush_color = "#ff0000"
    app.on_press(DummyEvent(100, 100))
    app.on_drag(DummyEvent(150, 100))
    app.on_release(DummyEvent(150, 100))

    # Verify pixel changed from white to red
    assert app.image.getpixel((125, 100)) == (255, 0, 0)

    # Clear canvas and verify pixel resets to white
    app.clear_canvas()
    assert app.image.getpixel((125, 100)) == (255, 255, 255)
    root.destroy()

def test_tooltip_shows_and_hides():
    root = tk.Tk()
    root.update()

    btn = tk.Button(root, text="Test")
    btn.pack()
    root.update()

    tip = ToolTip(btn, "Brush Tool", delay=50)

    # Simulate mouse entering the button
    btn.event_generate("<Enter>")
    root.update()

    # Wait slightly longer than the 50ms delay and pump Tk's event loop
    time.sleep(0.08)
    root.update()

    assert tip.tip_window is not None, "Tooltip window was never created"
    assert tip.tip_window.winfo_exists() == 1
    assert tip.tip_window.winfo_ismapped() == 1

    # Verify the label text inside the tooltip
    labels = [w for w in tip.tip_window.winfo_children() if isinstance(w, tk.Label)]
    assert len(labels) == 1
    assert labels[0].cget("text") == "Brush Tool"

    # Simulate mouse leaving the button and verify cleanup
    btn.event_generate("<Leave>")
    root.update()
    assert tip.tip_window is None

    root.destroy()

def test_undo_and_redo():
    root = tk.Tk()
    app = SimplePaintApp(root)

    # Draw a red stroke
    app.brush_color = "#ff0000"
    app.on_press(DummyEvent(100, 100))
    app.on_drag(DummyEvent(150, 100))
    app.on_release(DummyEvent(150, 100))
    assert app.image.getpixel((125, 100)) == (255, 0, 0)

    # Undo restores white canvas
    app.undo()
    assert app.image.getpixel((125, 100)) == (255, 255, 255)

    # Redo restores red stroke
    app.redo()
    assert app.image.getpixel((125, 100)) == (255, 0, 0)

    root.destroy()

def test_shape_dropdown_selection():
    root = tk.Tk()
    app = SimplePaintApp(root)

    # Select triangle from shapes dropdown
    app.set_tool("triangle")
    assert app.tool == "triangle"
    assert app.current_shape == "triangle"
    assert app.tool_buttons["shape"].cget("relief") == tk.SUNKEN
    assert app.tool_buttons["brush"].cget("relief") == tk.RAISED
    assert app.shape_tooltip.text == "Shapes (Triangle)"

    # Draw a triangle and verify pixel on bottom edge
    app.brush_color = "#0000ff"
    app.on_press(DummyEvent(100, 100))
    app.on_release(DummyEvent(200, 200))
    assert app.image.getpixel((150, 200)) == (0, 0, 255)

    root.destroy()

def test_fill_bucket_and_undo():
    root = tk.Tk()
    app = SimplePaintApp(root)

    # Draw a black rectangle from (50, 50) to (150, 150)
    app.set_tool("rectangle")
    app.brush_color = "#000000"
    app.on_press(DummyEvent(50, 50))
    app.on_release(DummyEvent(150, 150))

    # Fill inside the rectangle with green
    app.set_tool("fill")
    app.brush_color = "#00ff00"
    app.on_press(DummyEvent(100, 100))

    # Inside should be green; outside should remain white
    assert app.image.getpixel((100, 100)) == (0, 255, 0)
    assert app.image.getpixel((10, 10)) == (255, 255, 255)

    # Undo should revert the fill back to white
    app.undo()
    assert app.image.getpixel((100, 100)) == (255, 255, 255)

    root.destroy()

def test_shape_outline_and_fill_toggle():
    root = tk.Tk()
    app = SimplePaintApp(root)

    app.set_tool("rectangle")
    app.brush_color = "#000000"
    app.fill_color = "#ff0000"
    app.brush_size = 2

    # Outline-only mode (default)
    app.on_press(DummyEvent(20, 20))
    app.on_release(DummyEvent(80, 80))
    assert app.image.getpixel((50, 50)) == (255, 255, 255)  # Interior stays white

    # Toggle fill on
    app.toggle_shape_fill()
    assert app.fill_shapes is True
    app.on_press(DummyEvent(120, 20))
    app.on_release(DummyEvent(180, 80))
    assert app.image.getpixel((150, 50)) == (255, 0, 0)    # Interior filled red
    assert app.image.getpixel((120, 50)) == (0, 0, 0)      # Border stays black

    root.destroy()