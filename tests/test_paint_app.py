import tkinter as tk
from ../paint_app import SimplePaintApp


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