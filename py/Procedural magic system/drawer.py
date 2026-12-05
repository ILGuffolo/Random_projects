
import tkinter as tk
from tkinter import filedialog, messagebox
import json
import math
from pathlib import Path


APP_TITLE = "Infinite Grid Drawer"
FILE_FORMAT = "infinite-grid-drawing"
FILE_VERSION = 2

GRID_SPACING = 40
MIN_ZOOM = 0.08
MAX_ZOOM = 8.0
ZOOM_FACTOR = 1.12

STROKE_COLOR = "#20242b"
STROKE_WIDTH = 2.0
PREVIEW_COLOR = "#2986e8"


class DrawerApp:

    def __init__(self, root):
        self.root = root
        self.root.title(APP_TITLE)
        self.root.geometry("1100x750")
        self.root.minsize(500, 350)

        # Camera
        self.camera_x = 0.0
        self.camera_y = 0.0
        self.zoom = 1.0

        # Document
        self.structures = []
        self.current_file = None

        # Drawing
        self.mode = "freehand"
        self.current_stroke = None
        self.operation_points = []

        # Importing
        self.pending_import = None
        self.import_scale = 1.0

        # Mouse
        self.space_down = False
        self.drag_mode = None
        self.last_mouse = None
        self.mouse_x = 0
        self.mouse_y = 0

        self.build_ui()
        self.bind_events()
        self.redraw()

    # ==================================================
    # UI
    # ==================================================

    def build_ui(self):

        toolbar = tk.Frame(self.root, padx=6, pady=6)
        toolbar.pack(side=tk.TOP, fill=tk.X)

        tk.Button(
            toolbar, text="New", command=self.new_drawing
        ).pack(side=tk.LEFT)

        tk.Button(
            toolbar, text="Open", command=self.load_drawing
        ).pack(side=tk.LEFT, padx=3)

        tk.Button(
            toolbar, text="Save", command=self.save_drawing
        ).pack(side=tk.LEFT)

        tk.Button(
            toolbar, text="Save as", command=self.save_drawing_as
        ).pack(side=tk.LEFT, padx=3)

        tk.Button(
            toolbar,
            text="Import drawing",
            command=self.import_drawing
        ).pack(side=tk.LEFT, padx=(8, 3))

        modes = tk.Frame(self.root, padx=6, pady=4)
        modes.pack(side=tk.TOP, fill=tk.X)

        self.mode_buttons = {}

        for mode, label in [
            ("freehand", "Freehand"),
            ("line", "Line"),
            ("circle", "Circle"),
            ("curve", "Curve"),
        ]:

            button = tk.Button(
                modes,
                text=label,
                command=lambda m=mode: self.set_mode(m)
            )

            button.pack(side=tk.LEFT, padx=2)
            self.mode_buttons[mode] = button

        self.status = tk.StringVar()

        tk.Label(
            modes,
            textvariable=self.status,
            anchor="e"
        ).pack(side=tk.RIGHT, fill=tk.X, expand=True)

        self.canvas = tk.Canvas(
            self.root,
            background="#fbfcfe",
            highlightthickness=0,
            cursor="crosshair"
        )

        self.canvas.pack(fill=tk.BOTH, expand=True)

        tk.Label(
            self.root,
            text=(
                "Draw: left click/drag | Pan: middle drag or "
                "Space + left drag | Zoom: wheel | "
                "Escape: cancel"
            ),
            anchor="w",
            padx=8,
            pady=5
        ).pack(side=tk.BOTTOM, fill=tk.X)

        self.update_mode_buttons()

    def bind_events(self):

        self.canvas.bind(
            "<Configure>",
            lambda e: self.redraw()
        )

        self.canvas.bind(
            "<ButtonPress-1>", self.on_left_down
        )

        self.canvas.bind(
            "<B1-Motion>", self.on_left_drag
        )

        self.canvas.bind(
            "<ButtonRelease-1>", self.on_left_up
        )

        self.canvas.bind(
            "<ButtonPress-2>", self.on_pan_down
        )

        self.canvas.bind(
            "<B2-Motion>", self.on_pan_drag
        )

        self.canvas.bind(
            "<ButtonRelease-2>", self.on_pan_up
        )

        self.canvas.bind(
            "<Motion>", self.on_mouse_move
        )

        self.canvas.bind(
            "<Button-4>",
            lambda e: self.zoom_at(
                e.x, e.y, ZOOM_FACTOR
            )
        )

        self.canvas.bind(
            "<Button-5>",
            lambda e: self.zoom_at(
                e.x, e.y, 1 / ZOOM_FACTOR
            )
        )

        self.canvas.bind(
            "<MouseWheel>", self.on_mousewheel
        )

        self.root.bind_all(
            "<KeyPress-space>", self.on_space_down
        )

        self.root.bind_all(
            "<KeyRelease-space>", self.on_space_up
        )

        self.root.bind_all(
            "<Escape>", lambda e: self.cancel_operation()
        )

        self.root.bind_all(
            "<Control-s>", lambda e: self.save_drawing()
        )

        self.root.bind_all(
            "<Control-o>", lambda e: self.load_drawing()
        )

        self.root.bind_all(
            "<Control-i>", lambda e: self.import_drawing()
        )

        self.root.bind_all(
            "<Control-n>", lambda e: self.new_drawing()
        )

    # ==================================================
    # MODES
    # ==================================================

    def set_mode(self, mode):

        self.cancel_operation()

        self.mode = mode
        self.update_mode_buttons()
        self.redraw()

    def update_mode_buttons(self):

        for mode, button in self.mode_buttons.items():

            if mode == self.mode:
                button.configure(
                    relief=tk.SUNKEN,
                    background="#cce4ff"
                )
            else:
                button.configure(
                    relief=tk.RAISED,
                    background="#f0f0f0"
                )

    # ==================================================
    # COORDINATES
    # ==================================================

    def screen_to_world(self, sx, sy):

        width = max(self.canvas.winfo_width(), 1)
        height = max(self.canvas.winfo_height(), 1)

        wx = self.camera_x + (
            sx - width / 2
        ) / self.zoom

        wy = self.camera_y + (
            sy - height / 2
        ) / self.zoom

        return wx, wy

    def world_to_screen(self, wx, wy):

        width = max(self.canvas.winfo_width(), 1)
        height = max(self.canvas.winfo_height(), 1)

        sx = width / 2 + (
            wx - self.camera_x
        ) * self.zoom

        sy = height / 2 + (
            wy - self.camera_y
        ) * self.zoom

        return sx, sy

    # ==================================================
    # MOUSE INPUT
    # ==================================================

    def on_mouse_move(self, event):

        self.mouse_x = event.x
        self.mouse_y = event.y

        if self.pending_import or self.operation_points:
            self.redraw()

    def on_left_down(self, event):

        if self.space_down:
            self.drag_mode = "pan"
            self.last_mouse = (event.x, event.y)
            return

        if self.pending_import is not None:

            self.place_imported_drawing(event)
            return

        if self.mode == "freehand":
            self.start_freehand(event)

        else:
            self.add_operation_point(event)

    def on_left_drag(self, event):

        if self.drag_mode == "pan":
            self.pan_to(event.x, event.y)
            return

        if self.mode == "freehand" and self.current_stroke:
            self.add_freehand_point(event)

    def on_left_up(self, event):

        if self.drag_mode == "pan":
            self.drag_mode = None
            self.last_mouse = None
            return

        if self.mode == "freehand":
            self.current_stroke = None

    # ==================================================
    # FREEHAND
    # ==================================================

    def start_freehand(self, event):

        wx, wy = self.screen_to_world(
            event.x, event.y
        )

        structure = {
            "id": self.next_structure_id(),
            "anchor": [wx, wy],
            "scale": 1.0,

            "geometry": {
                "type": "polyline",
                "points": [[0.0, 0.0]]
            },

            "style": {
                "color": STROKE_COLOR,
                "width": STROKE_WIDTH
            }
        }

        self.structures.append(structure)
        self.current_stroke = structure

        self.redraw()

    def add_freehand_point(self, event):

        wx, wy = self.screen_to_world(
            event.x, event.y
        )

        ax, ay = self.current_stroke["anchor"]

        point = [wx - ax, wy - ay]

        points = self.current_stroke[
            "geometry"
        ]["points"]

        previous = points[-1]

        distance = math.hypot(
            point[0] - previous[0],
            point[1] - previous[1]
        )

        if distance >= 0.5:
            points.append(point)
            self.redraw()

    # ==================================================
    # GEOMETRIC PRIMITIVES
    # ==================================================

    def add_operation_point(self, event):

        wx, wy = self.screen_to_world(
            event.x, event.y
        )

        self.operation_points.append([wx, wy])

        required_points = {
            "line": 2,
            "circle": 2,
            "curve": 3
        }

        if len(self.operation_points) >= required_points[self.mode]:
            self.finish_geometric_structure()

        self.redraw()

    def finish_geometric_structure(self):

        points = self.operation_points

        anchor = points[0]

        local_points = [
            [p[0] - anchor[0], p[1] - anchor[1]]
            for p in points
        ]

        if self.mode == "line":

            geometry = {
                "type": "line",
                "points": local_points
            }

        elif self.mode == "circle":

            dx, dy = local_points[1]

            radius = math.hypot(dx, dy)

            geometry = {
                "type": "circle",
                "radius": radius
            }

        elif self.mode == "curve":

            geometry = {
                "type": "bezier",
                "points": local_points
            }

        else:
            return

        structure = {
            "id": self.next_structure_id(),
            "anchor": anchor,
            "scale": 1.0,
            "geometry": geometry,
            "style": {
                "color": STROKE_COLOR,
                "width": STROKE_WIDTH
            }
        }

        self.structures.append(structure)

        self.operation_points = []

        self.redraw()

    # ==================================================
    # LIVE PREVIEW
    # ==================================================

    def draw_preview(self):

        if self.pending_import is not None:

            wx, wy = self.screen_to_world(
                self.mouse_x, self.mouse_y
            )

            # First click position is the new drawing anchor.
            anchor = self.pending_import["preview_anchor"]

            if anchor is None:

                # Before choosing the anchor, follow the cursor.
                preview_x, preview_y = wx, wy
                self.import_scale = 1.0

            else:

                # After choosing the anchor, mouse distance controls scale.
                preview_x, preview_y = anchor

                anchor_sx, anchor_sy = self.world_to_screen(
                    preview_x, preview_y
                )

                distance = math.hypot(
                    self.mouse_x - anchor_sx,
                    self.mouse_y - anchor_sy
                )

                # 100 pixels = scale 1.0
                self.import_scale = max(0.01, distance / 100)

            original_anchor = self.pending_import["original_anchor"]

            for original in self.pending_import["structures"]:

                structure = json.loads(json.dumps(original))

                old_x, old_y = structure["anchor"]

                structure["anchor"] = [
                    preview_x + (old_x - original_anchor[0]) * self.import_scale,
                    preview_y + (old_y - original_anchor[1]) * self.import_scale
                ]

                structure["scale"] = (
                    structure.get("scale", 1.0) * self.import_scale
                )

                self.draw_structure_preview(structure)

            sx, sy = self.world_to_screen(preview_x, preview_y)

            self.canvas.create_oval(
                sx - 5, sy - 5,
                sx + 5, sy + 5,
                outline=PREVIEW_COLOR,
                width=2
            )

            self.canvas.create_text(
                sx + 12, sy - 12,
                text=f"Scale: {self.import_scale:.2f}x",
                fill=PREVIEW_COLOR,
                anchor="sw"
            )

            return


        if not self.operation_points:
            return

        points = self.operation_points

        mx, my = self.screen_to_world(
            self.mouse_x, self.mouse_y
        )

        if self.mode == "line":

            if len(points) == 1:
                self.draw_preview_line(
                    points[0], [mx, my]
                )

        elif self.mode == "circle":

            if len(points) == 1:

                center = points[0]

                radius = math.hypot(
                    mx - center[0],
                    my - center[1]
                )

                self.draw_preview_circle(
                    center, radius
                )

        elif self.mode == "curve":

            if len(points) == 1:

                self.draw_preview_line(
                    points[0], [mx, my]
                )

            elif len(points) == 2:

                self.draw_preview_bezier(
                    points[0],
                    points[1],
                    [mx, my]
                )

        # Display selected anchor points.
        for point in points:

            sx, sy = self.world_to_screen(
                point[0], point[1]
            )

            self.canvas.create_oval(
                sx - 4, sy - 4,
                sx + 4, sy + 4,
                fill=PREVIEW_COLOR,
                outline="white"
            )

    def draw_preview_line(self, a, b):

        x1, y1 = self.world_to_screen(*a)
        x2, y2 = self.world_to_screen(*b)

        self.canvas.create_line(
            x1, y1, x2, y2,
            fill=PREVIEW_COLOR,
            width=2,
            dash=(5, 3)
        )

    def draw_preview_circle(self, center, radius):

        cx, cy = self.world_to_screen(*center)

        r = radius * self.zoom

        self.canvas.create_oval(
            cx - r, cy - r,
            cx + r, cy + r,
            outline=PREVIEW_COLOR,
            width=2,
            dash=(5, 3)
        )

    def draw_preview_bezier(self, start, control, end):

        points = self.calculate_bezier(
            start, control, end
        )

        coords = []

        for x, y in points:

            sx, sy = self.world_to_screen(x, y)

            coords.extend([sx, sy])

        self.canvas.create_line(
            *coords,
            fill=PREVIEW_COLOR,
            width=2,
            dash=(5, 3)
        )

        # Show control polygon.
        self.draw_preview_line(start, control)
        self.draw_preview_line(control, end)


    def draw_structure_preview(self, structure):

        anchor_x, anchor_y = structure["anchor"]

        scale = structure.get("scale", 1.0)

        geometry = structure["geometry"]
        kind = geometry["type"]

        style = structure.get("style", {})

        color = PREVIEW_COLOR
        line_width = max(
            1,
            style.get("width", STROKE_WIDTH)
        )

        def transform(point):

            wx = anchor_x + point[0] * scale
            wy = anchor_y + point[1] * scale

            return self.world_to_screen(wx, wy)

        if kind in ("polyline", "line"):

            points = [
                transform(p)
                for p in geometry["points"]
            ]

            if len(points) >= 2:

                coords = []

                for x, y in points:
                    coords.extend([x, y])

                self.canvas.create_line(
                    *coords,
                    fill=color,
                    width=line_width,
                    dash=(5, 3)
                )

        elif kind == "circle":

            cx, cy = transform([0, 0])

            radius = (
                geometry["radius"] * scale * self.zoom
            )

            self.canvas.create_oval(
                cx - radius, cy - radius,
                cx + radius, cy + radius,
                outline=color,
                width=line_width,
                dash=(5, 3)
            )

        elif kind == "bezier":

            points = geometry["points"]

            world_points = [
                [
                    anchor_x + p[0] * scale,
                    anchor_y + p[1] * scale
                ]
                for p in points
            ]

            curve = self.calculate_bezier(
                world_points[0],
                world_points[1],
                world_points[2]
            )

            coords = []

            for point in curve:

                sx, sy = self.world_to_screen(*point)

                coords.extend([sx, sy])

            self.canvas.create_line(
                *coords,
                fill=color,
                width=line_width,
                dash=(5, 3)
            )


    # ==================================================
    # BEZIER MATHEMATICS
    # ==================================================

    @staticmethod
    def calculate_bezier(start, control, end, steps=40):

        result = []

        for i in range(steps + 1):

            t = i / steps
            u = 1 - t

            x = (
                u * u * start[0]
                + 2 * u * t * control[0]
                + t * t * end[0]
            )

            y = (
                u * u * start[1]
                + 2 * u * t * control[1]
                + t * t * end[1]
            )

            result.append([x, y])

        return result

    # ==================================================
    # IMPORT STRUCTURE
    # ==================================================

    
    def import_drawing(self):

        filename = filedialog.askopenfilename(
            title="Import drawing",
            filetypes=[
                ("Drawing files", "*.json"),
                ("All files", "*.*")
            ]
        )

        if not filename:
            return

        try:

            with open(filename, "r", encoding="utf-8") as file:
                data = json.load(file)

            if data.get("format") != FILE_FORMAT:
                raise ValueError("Unsupported drawing format.")

            structures = data.get("structures")

            if not isinstance(structures, list) or not structures:
                raise ValueError("The drawing contains no structures.")

            self.validate_structures(structures)

            # Deep copy the entire drawing geometry.
            imported_structures = json.loads(
                json.dumps(structures)
            )

            # Calculate the center of the imported drawing's bounding box.
            min_x, min_y, max_x, max_y = self.get_drawing_bounds(
                imported_structures
            )

            anchor_x = (min_x + max_x) / 2
            anchor_y = (min_y + max_y) / 2

            self.pending_import = {
                "structures": imported_structures,
                "original_anchor": [anchor_x, anchor_y],
                "preview_anchor": None
            }

            self.import_scale = 1.0

            self.status.set(
                "Move mouse to position anchor and scale. "
                "Left-click to place, Escape to cancel."
            )

            self.redraw()

        except (
            OSError,
            json.JSONDecodeError,
            TypeError,
            ValueError,
            KeyError
        ) as error:

            messagebox.showerror("Import failed", str(error))


    def get_drawing_bounds(self, structures):

        min_x = float("inf")
        min_y = float("inf")
        max_x = float("-inf")
        max_y = float("-inf")

        for structure in structures:

            ax, ay = structure["anchor"]
            scale = structure.get("scale", 1.0)

            geometry = structure["geometry"]
            kind = geometry["type"]

            points = []

            if kind in ("polyline", "line", "bezier"):
                points = geometry["points"]

            elif kind == "circle":

                radius = geometry["radius"]

                points = [
                    [-radius, -radius],
                    [radius, radius]
                ]

            for px, py in points:

                x = ax + px * scale
                y = ay + py * scale

                min_x = min(min_x, x)
                min_y = min(min_y, y)

                max_x = max(max_x, x)
                max_y = max(max_y, y)

        if min_x == float("inf"):
            return 0, 0, 0, 0

        return min_x, min_y, max_x, max_y


    def place_imported_drawing(self, event):

        wx, wy = self.screen_to_world(
            event.x, event.y
        )

        # First click: establish anchor.
        if self.pending_import["preview_anchor"] is None:

            self.pending_import["preview_anchor"] = [wx, wy]

            self.status.set(
                "Move mouse to scale the drawing. "
                "Left-click again to confirm."
            )

            self.redraw()
            return

        # Second click: confirm placement.
        anchor_x, anchor_y = self.pending_import["preview_anchor"]

        original_anchor = self.pending_import["original_anchor"]

        scale = self.import_scale

        for original in self.pending_import["structures"]:

            structure = json.loads(json.dumps(original))

            old_x, old_y = structure["anchor"]

            structure["anchor"] = [
                anchor_x + (old_x - original_anchor[0]) * scale,
                anchor_y + (old_y - original_anchor[1]) * scale
            ]

            structure["scale"] = (
                structure.get("scale", 1.0) * scale
            )

            structure["id"] = self.next_structure_id()

            self.structures.append(structure)

        self.pending_import = None
        self.import_scale = 1.0

        self.status.set("Drawing imported successfully.")

        self.redraw()

    # ==================================================
    # PAN AND ZOOM
    # ==================================================

    def on_pan_down(self, event):

        self.drag_mode = "pan"
        self.last_mouse = (event.x, event.y)

    def on_pan_drag(self, event):

        if self.drag_mode == "pan":
            self.pan_to(event.x, event.y)

    def on_pan_up(self, event):

        self.drag_mode = None
        self.last_mouse = None

    def pan_to(self, sx, sy):

        if self.last_mouse is None:
            self.last_mouse = (sx, sy)
            return

        old_x, old_y = self.last_mouse

        self.camera_x -= (sx - old_x) / self.zoom
        self.camera_y -= (sy - old_y) / self.zoom

        self.last_mouse = (sx, sy)

        self.redraw()

    def on_mousewheel(self, event):

        factor = (
            ZOOM_FACTOR
            if event.delta > 0
            else 1 / ZOOM_FACTOR
        )

        self.zoom_at(event.x, event.y, factor)

    def zoom_at(self, sx, sy, factor):

        old_x, old_y = self.screen_to_world(sx, sy)

        self.zoom = max(
            MIN_ZOOM,
            min(MAX_ZOOM, self.zoom * factor)
        )

        width = max(self.canvas.winfo_width(), 1)
        height = max(self.canvas.winfo_height(), 1)

        self.camera_x = old_x - (
            sx - width / 2
        ) / self.zoom

        self.camera_y = old_y - (
            sy - height / 2
        ) / self.zoom

        self.redraw()

    def on_space_down(self, event):

        self.space_down = True

    def on_space_up(self, event):

        self.space_down = False

    # ==================================================
    # RENDERING
    # ==================================================

    def redraw(self):

        if not hasattr(self, "canvas"):
            return

        self.canvas.delete("all")

        width = max(self.canvas.winfo_width(), 1)
        height = max(self.canvas.winfo_height(), 1)

        self.draw_grid(width, height)

        for structure in self.structures:
            self.draw_structure(structure)

        self.draw_preview()

        self.status.set(
            f"{len(self.structures)} structures | "
            f"Zoom: {self.zoom:.2f}x | "
            f"Mode: {self.mode}"
        )

    def draw_grid(self, width, height):

        left, top = self.screen_to_world(0, 0)
        right, bottom = self.screen_to_world(width, height)

        spacing = GRID_SPACING

        while spacing * self.zoom < 8:
            spacing *= 2

        while spacing * self.zoom > 100:
            spacing /= 2

        x = math.floor(left / spacing) * spacing

        while x <= right + spacing:

            sx, _ = self.world_to_screen(x, 0)

            axis = abs(x) < spacing * 1e-8

            self.canvas.create_line(
                sx, 0, sx, height,
                fill="#aeb8c5" if axis else "#e8edf3",
                width=2 if axis else 1
            )

            x += spacing

        y = math.floor(top / spacing) * spacing

        while y <= bottom + spacing:

            _, sy = self.world_to_screen(0, y)

            axis = abs(y) < spacing * 1e-8

            self.canvas.create_line(
                0, sy, width, sy,
                fill="#aeb8c5" if axis else "#e8edf3",
                width=2 if axis else 1
            )

            y += spacing

    def draw_structure(self, structure):

        anchor_x, anchor_y = structure["anchor"]

        scale = structure.get("scale", 1.0)

        geometry = structure["geometry"]
        geometry_type = geometry["type"]

        style = structure.get("style", {})

        color = style.get("color", STROKE_COLOR)

        line_width = max(
            1,
            style.get("width", STROKE_WIDTH)
        )

        def transform(point):

            wx = anchor_x + point[0] * scale
            wy = anchor_y + point[1] * scale

            return self.world_to_screen(wx, wy)

        if geometry_type in ("polyline", "line"):

            points = [
                transform(p)
                for p in geometry["points"]
            ]

            if len(points) == 1:

                x, y = points[0]

                self.canvas.create_oval(
                    x - 1, y - 1, x + 1, y + 1,
                    fill=color, outline=color
                )

            elif len(points) >= 2:

                coords = []

                for x, y in points:
                    coords.extend([x, y])

                self.canvas.create_line(
                    *coords,
                    fill=color,
                    width=line_width,
                    capstyle=tk.ROUND,
                    joinstyle=tk.ROUND
                )

        elif geometry_type == "circle":

            center = transform([0, 0])

            radius = (
                geometry["radius"] * scale * self.zoom
            )

            cx, cy = center

            self.canvas.create_oval(
                cx - radius, cy - radius,
                cx + radius, cy + radius,
                outline=color,
                width=line_width
            )

        elif geometry_type == "bezier":

            points = geometry["points"]

            world_points = [
                [
                    anchor_x + p[0] * scale,
                    anchor_y + p[1] * scale
                ]
                for p in points
            ]

            curve = self.calculate_bezier(
                world_points[0],
                world_points[1],
                world_points[2]
            )

            coords = []

            for p in curve:

                sx, sy = self.world_to_screen(*p)

                coords.extend([sx, sy])

            self.canvas.create_line(
                *coords,
                fill=color,
                width=line_width,
                capstyle=tk.ROUND,
                joinstyle=tk.ROUND
            )

    # ==================================================
    # DOCUMENT OPERATIONS
    # ==================================================

    def next_structure_id(self):

        existing = {
            s["id"] for s in self.structures
        }

        index = 1

        while f"structure_{index}" in existing:
            index += 1

        return f"structure_{index}"

    def document_data(self):

        return {
            "format": FILE_FORMAT,
            "version": FILE_VERSION,

            "camera": {
                "center": [
                    self.camera_x,
                    self.camera_y
                ],
                "zoom": self.zoom
            },

            "structures": self.structures
        }

    def new_drawing(self):

        if self.structures:

            if not messagebox.askyesno(
                "New drawing",
                "Discard the current drawing?"
            ):
                return

        self.structures = []
        self.current_file = None

        self.camera_x = 0
        self.camera_y = 0
        self.zoom = 1

        self.cancel_operation()
        self.redraw()

    def save_drawing(self):

        if self.current_file is None:
            return self.save_drawing_as()

        try:

            with open(
                self.current_file,
                "w",
                encoding="utf-8"
            ) as file:

                json.dump(
                    self.document_data(),
                    file,
                    indent=2
                )

        except (OSError, TypeError, ValueError) as error:

            messagebox.showerror("Save failed", str(error))

    def save_drawing_as(self):

        filename = filedialog.asksaveasfilename(
            defaultextension=".json",
            filetypes=[
                ("Drawing files", "*.json"),
                ("All files", "*.*")
            ],
            initialfile="drawing.json"
        )

        if not filename:
            return

        self.current_file = Path(filename)
        self.save_drawing()

    def load_drawing(self):

        filename = filedialog.askopenfilename(
            filetypes=[
                ("Drawing files", "*.json"),
                ("All files", "*.*")
            ]
        )

        if not filename:
            return

        try:

            with open(
                filename,
                "r",
                encoding="utf-8"
            ) as file:

                data = json.load(file)

            if data.get("format") != FILE_FORMAT:
                raise ValueError("Unsupported file format.")

            if data.get("version") not in (1, 2):
                raise ValueError("Unsupported file version.")

            structures = data.get("structures")

            if not isinstance(structures, list):
                raise ValueError("Invalid structures list.")

            self.validate_structures(structures)

            camera = data.get("camera", {})

            center = camera.get("center", [0, 0])
            zoom = float(camera.get("zoom", 1))

            if (
                not isinstance(center, list)
                or len(center) != 2
                or not all(
                    math.isfinite(float(v))
                    for v in center
                )
                or not math.isfinite(zoom)
                or not MIN_ZOOM <= zoom <= MAX_ZOOM
            ):
                raise ValueError("Invalid camera settings.")

            self.structures = structures

            self.camera_x = float(center[0])
            self.camera_y = float(center[1])
            self.zoom = zoom

            self.current_file = Path(filename)

            self.cancel_operation()
            self.redraw()

        except (
            OSError,
            json.JSONDecodeError,
            TypeError,
            ValueError,
            KeyError
        ) as error:

            messagebox.showerror("Load failed", str(error))

    # ==================================================
    # VALIDATION
    # ==================================================

    @staticmethod
    def validate_structures(structures):

        for index, structure in enumerate(structures):

            if not isinstance(structure, dict):
                raise ValueError(f"Invalid structure {index}.")

            anchor = structure.get("anchor")

            if (
                not isinstance(anchor, list)
                or len(anchor) != 2
                or not all(
                    math.isfinite(float(v))
                    for v in anchor
                )
            ):
                raise ValueError(f"Invalid anchor in structure {index}.")

            geometry = structure.get("geometry")

            if not isinstance(geometry, dict):
                raise ValueError(f"Invalid geometry in structure {index}.")

            kind = geometry.get("type")

            if kind in ("polyline", "line"):

                points = geometry.get("points")

                if not isinstance(points, list) or not points:
                    raise ValueError(f"Invalid points in structure {index}.")

                for point in points:
                    if (
                        not isinstance(point, list)
                        or len(point) != 2
                        or not all(
                            math.isfinite(float(v))
                            for v in point
                        )
                    ):
                        raise ValueError(f"Invalid point in structure {index}.")

                if kind == "line" and len(points) != 2:
                    raise ValueError(f"Invalid line in structure {index}.")

            elif kind == "circle":

                radius = float(geometry.get("radius", 0))

                if not math.isfinite(radius) or radius <= 0:
                    raise ValueError(f"Invalid circle in structure {index}.")

            elif kind == "bezier":

                points = geometry.get("points")

                if not isinstance(points, list) or len(points) != 3:
                    raise ValueError(f"Invalid curve in structure {index}.")

                for point in points:
                    if (
                        not isinstance(point, list)
                        or len(point) != 2
                        or not all(
                            math.isfinite(float(v))
                            for v in point
                        )
                    ):
                        raise ValueError(f"Invalid curve point in structure {index}.")

            else:
                raise ValueError(
                    f"Unsupported geometry type: {kind}"
                )

            scale = float(structure.get("scale", 1))

            if not math.isfinite(scale) or scale <= 0:
                raise ValueError(f"Invalid scale in structure {index}.")

    # ==================================================
    # CANCEL OPERATIONS
    # ==================================================

    def cancel_operation(self):

        self.operation_points = []
        self.current_stroke = None
        self.pending_import = None

        self.redraw()


def main():

    root = tk.Tk()

    app = DrawerApp(root)

    root.mainloop()


if __name__ == "__main__":
    main()
