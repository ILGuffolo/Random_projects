#!/usr/bin/env python3
"""
drawer.py — a small, reusable SVG drawing editor.

Features
--------
- Draw lines, circles, and quadratic curves.
- Select, move, recolor, resize stroke width, and delete objects.
- Save/load editable projects as .draw.json files.
- Export the whole canvas or the selected objects as SVG.
- Import simple SVG files as editable objects/components.

SVG import intentionally supports the common primitives <line>, <circle>,
<ellipse>, and simple <path> data using M/m, L/l, H/h, V/v, Q/q, C/c and Z/z.
Unsupported SVG features (stylesheets, filters, clipping, transforms, etc.)
are ignored. The editor's own SVG exports round-trip cleanly.
"""
import json
import math
import re
import tkinter as tk
from tkinter import colorchooser, filedialog, messagebox, simpledialog
import xml.etree.ElementTree as ET

BG = "#20242b"
GRID = "#2b313a"
FG = "#e8edf2"
ACCENT = "#6db6ff"
DEFAULT_STROKE = "#e8edf2"
DEFAULT_WIDTH = 3
PROJECT_VERSION = 1


def sample_quadratic(p0, p1, p2, steps=36):
    points = []
    for i in range(steps + 1):
        t = i / steps
        u = 1 - t
        x = u*u*p0[0] + 2*u*t*p1[0] + t*t*p2[0]
        y = u*u*p0[1] + 2*u*t*p1[1] + t*t*p2[1]
        points.append((x, y))
    return points


def obj_points(obj):
    kind = obj["type"]
    if kind == "line":
        return [obj["start"], obj["end"]]
    if kind == "circle":
        x, y = obj["center"]
        r = obj["radius"]
        return [(x-r, y-r), (x+r, y+r)]
    if kind == "curve":
        return [obj["start"], obj["control"], obj["end"]]
    return []


def bounds(obj):
    pts = obj_points(obj)
    if not pts:
        return (0, 0, 0, 0)
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    pad = max(7, float(obj.get("width", DEFAULT_WIDTH)) + 4)
    return min(xs)-pad, min(ys)-pad, max(xs)+pad, max(ys)+pad


def translate(obj, dx, dy):
    obj = dict(obj)
    for key in ("start", "end", "control", "center"):
        if key in obj:
            obj[key] = [obj[key][0] + dx, obj[key][1] + dy]
    return obj


def svg_color(value):
    return value if value and value != "none" else "none"


def parse_number(value, default=0.0):
    try:
        return float(re.match(r"[-+]?(?:\\d*\\.\\d+|\\d+\\.?\\d*)(?:[eE][-+]?\\d+)?", str(value)).group())
    except Exception:
        return default


def parse_path_data(d, stroke, width):
    """Read basic SVG path commands into separate editable line/curve objects."""
    tokens = re.findall(r"[MmLlHhVvQqCcZz]|[-+]?(?:\\d*\\.\\d+|\\d+\\.?\\d*)(?:[eE][-+]?\\d+)?", d)
    out, i, cmd = [], 0, None
    current = (0.0, 0.0)
    sub_start = current

    def nums(n):
        nonlocal i
        if i + n > len(tokens):
            raise ValueError("Incomplete SVG path")
        vals = [float(v) for v in tokens[i:i+n]]
        i += n
        return vals

    while i < len(tokens):
        if tokens[i].isalpha():
            cmd = tokens[i]
            i += 1
        if cmd is None:
            break
        rel = cmd.islower()
        op = cmd.upper()
        if op == "Z":
            if current != sub_start:
                out.append({"type":"line", "start":list(current), "end":list(sub_start),
                            "stroke":stroke, "width":width})
            current = sub_start
            cmd = None
            continue
        if op == "M":
            x, y = nums(2)
            if rel: x, y = current[0]+x, current[1]+y
            current = (x, y)
            sub_start = current
            # Subsequent coordinate pairs after M are implicit L.
            cmd = "l" if rel else "L"
        elif op == "L":
            x, y = nums(2)
            if rel: x, y = current[0]+x, current[1]+y
            nxt = (x, y)
            out.append({"type":"line", "start":list(current), "end":list(nxt),
                        "stroke":stroke, "width":width})
            current = nxt
        elif op == "H":
            x = nums(1)[0]
            if rel: x += current[0]
            nxt = (x, current[1])
            out.append({"type":"line", "start":list(current), "end":list(nxt),
                        "stroke":stroke, "width":width})
            current = nxt
        elif op == "V":
            y = nums(1)[0]
            if rel: y += current[1]
            nxt = (current[0], y)
            out.append({"type":"line", "start":list(current), "end":list(nxt),
                        "stroke":stroke, "width":width})
            current = nxt
        elif op == "Q":
            x1, y1, x, y = nums(4)
            if rel:
                x1, y1, x, y = x1+current[0], y1+current[1], x+current[0], y+current[1]
            out.append({"type":"curve", "start":list(current), "control":[x1,y1],
                        "end":[x,y], "stroke":stroke, "width":width})
            current = (x, y)
        elif op == "C":
            # Cubic SVG curves are approximated by a chain of short editable lines.
            x1,y1,x2,y2,x,y = nums(6)
            if rel:
                x1,y1,x2,y2,x,y = (x1+current[0],y1+current[1],x2+current[0],
                                    y2+current[1],x+current[0],y+current[1])
            p0 = current
            for s in range(1, 25):
                t=s/24; u=1-t
                px=u**3*p0[0]+3*u*u*t*x1+3*u*t*t*x2+t**3*x
                py=u**3*p0[1]+3*u*u*t*y1+3*u*t*t*y2+t**3*y
                if s == 1: prev = p0
                out.append({"type":"line","start":list(prev),"end":[px,py],
                            "stroke":stroke,"width":width})
                prev=(px,py)
            current=(x,y)
        else:
            # Unknown command: stop rather than misread the remaining numbers.
            break
    return out


class Drawer:
    def __init__(self, root):
        self.root = root
        root.title("SVG Drawer")
        root.geometry("1100x760")
        root.minsize(720, 480)
        self.objects = []
        self.selected = set()
        self.tool = "select"
        self.stroke = DEFAULT_STROKE
        self.stroke_width = DEFAULT_WIDTH
        self.project_path = None
        self.drag_start = None
        self.preview_id = None
        self.curve_points = []
        self.status = tk.StringVar(value="Select an object, or choose a drawing tool.")
        self._build_ui()
        self.redraw()

    def _build_ui(self):
        toolbar = tk.Frame(self.root, bg="#171a20", padx=8, pady=7)
        toolbar.pack(side="top", fill="x")
        tools = [("Select", "select"), ("Line", "line"), ("Circle", "circle"), ("Curve", "curve")]
        self.tool_buttons = {}
        for label, name in tools:
            b = tk.Button(toolbar, text=label, command=lambda n=name:self.set_tool(n),
                          relief="flat", padx=12, pady=5, bg="#343b46", fg=FG,
                          activebackground="#465365", activeforeground="white")
            b.pack(side="left", padx=3)
            self.tool_buttons[name] = b
        tk.Label(toolbar, text="  Stroke", bg="#171a20", fg=FG).pack(side="left")
        tk.Button(toolbar, text="Choose", command=self.choose_color, bg="#343b46",
                  fg=FG, relief="flat").pack(side="left", padx=3)
        self.color_swatch = tk.Label(toolbar, bg=self.stroke, width=3, relief="sunken")
        self.color_swatch.pack(side="left", padx=3)
        tk.Label(toolbar, text="Width", bg="#171a20", fg=FG).pack(side="left", padx=(8,0))
        self.width_var = tk.StringVar(value=str(self.stroke_width))
        tk.Spinbox(toolbar, from_=1, to=30, width=4, textvariable=self.width_var,
                   command=self.apply_width, bg="#343b46", fg=FG,
                   buttonbackground="#465365").pack(side="left", padx=3)
        tk.Button(toolbar, text="Delete", command=self.delete_selected, bg="#633d45",
                  fg="white", relief="flat").pack(side="left", padx=(12,3))

        menu = tk.Frame(self.root, bg="#252a32", padx=8, pady=5)
        menu.pack(side="top", fill="x")
        actions = [
            ("New", self.new_project), ("Open project", self.open_project),
            ("Save project", self.save_project), ("Import SVG", self.import_svg),
            ("Export SVG", self.export_svg), ("Save selection as SVG", self.export_selection),
        ]
        for label, fn in actions:
            tk.Button(menu, text=label, command=fn, bg="#343b46", fg=FG,
                      relief="flat", padx=8).pack(side="left", padx=3)

        self.canvas = tk.Canvas(self.root, bg=BG, highlightthickness=0, cursor="crosshair")
        self.canvas.pack(fill="both", expand=True)
        self.canvas.bind("<Button-1>", self.on_press)
        self.canvas.bind("<B1-Motion>", self.on_drag)
        self.canvas.bind("<ButtonRelease-1>", self.on_release)
        self.canvas.bind("<Double-Button-1>", self.finish_curve)
        self.root.bind("<Delete>", lambda e:self.delete_selected())
        self.root.bind("<Control-s>", lambda e:self.save_project())
        self.root.bind("<Control-o>", lambda e:self.open_project())
        tk.Label(self.root, textvariable=self.status, anchor="w", bg="#171a20",
                 fg="#c8d0da", padx=9, pady=5).pack(side="bottom", fill="x")
        self.set_tool("select")

    def set_tool(self, name):
        self.tool = name
        for key, button in self.tool_buttons.items():
            button.configure(bg=ACCENT if key == name else "#343b46",
                             fg="#101820" if key == name else FG)
        self.curve_points = []
        self.status.set({
            "select":"Select and drag objects to move them. Shift-click to add/remove selection.",
            "line":"Drag from the line's start point to its end point.",
            "circle":"Drag from the circle's centre to its edge.",
            "curve":"Click start, click control point, then click end. Double-click to cancel."
        }[name])
        self.canvas.configure(cursor="arrow" if name == "select" else "crosshair")

    def choose_color(self):
        result = colorchooser.askcolor(color=self.stroke, title="Choose stroke color")
        if result and result[1]:
            self.stroke = result[1]
            self.color_swatch.configure(bg=self.stroke)
            for i in self.selected:
                self.objects[i]["stroke"] = self.stroke
            self.redraw()

    def apply_width(self):
        try:
            self.stroke_width = max(1, min(30, int(self.width_var.get())))
        except ValueError:
            self.width_var.set(str(self.stroke_width))
            return
        for i in self.selected:
            self.objects[i]["width"] = self.stroke_width
        self.redraw()

    def _event_point(self, event):
        return (self.canvas.canvasx(event.x), self.canvas.canvasy(event.y))

    def on_press(self, event):
        p = self._event_point(event)
        if self.tool == "select":
            hit = self.hit_test(p)
            if hit is None:
                if not (event.state & 0x0001):
                    self.selected.clear()
            elif event.state & 0x0001:
                if hit in self.selected: self.selected.remove(hit)
                else: self.selected.add(hit)
            else:
                if hit not in self.selected:
                    self.selected = {hit}
            self.drag_start = p
            self.redraw()
            return
        if self.tool == "curve":
            self.curve_points.append(p)
            if len(self.curve_points) == 1:
                self.status.set("Now click the curve's control point.")
            elif len(self.curve_points) == 2:
                self.status.set("Now click the curve's end point.")
            elif len(self.curve_points) == 3:
                self.objects.append({"type":"curve", "start":list(self.curve_points[0]),
                    "control":list(self.curve_points[1]), "end":list(self.curve_points[2]),
                    "stroke":self.stroke, "width":self.stroke_width})
                self.curve_points = []
                self.redraw()
                self.status.set("Curve added. Click start to draw another.")
            return
        self.drag_start = p
        self._draw_preview(p, p)

    def on_drag(self, event):
        p = self._event_point(event)
        if self.tool == "select" and self.drag_start and self.selected:
            dx, dy = p[0]-self.drag_start[0], p[1]-self.drag_start[1]
            if dx or dy:
                self.objects = [translate(o, dx, dy) if i in self.selected else o
                                for i, o in enumerate(self.objects)]
                self.drag_start = p
                self.redraw()
        elif self.tool in ("line", "circle") and self.drag_start:
            self._draw_preview(self.drag_start, p)

    def on_release(self, event):
        if self.tool not in ("line", "circle") or not self.drag_start:
            self.drag_start = None
            return
        a, b = self.drag_start, self._event_point(event)
        if math.hypot(a[0] - b[0], a[1] - b[1]) > 2:
            if self.tool == "line":
                obj = {"type":"line","start":list(a),"end":list(b)}
            else:
                obj = {"type":"circle","center":list(a),"radius":math.hypot(a[0] - b[0], a[1] - b[1])}
            obj.update(stroke=self.stroke, width=self.stroke_width)
            self.objects.append(obj)
        self.drag_start = None
        self.redraw()

    def finish_curve(self, event):
        if self.tool == "curve" and self.curve_points:
            self.curve_points = []
            self.redraw()
            self.status.set("Curve cancelled.")

    def _draw_preview(self, a, b):
        if self.preview_id:
            self.canvas.delete(self.preview_id)
        if self.tool == "line":
            self.preview_id = self.canvas.create_line(*a, *b, fill=self.stroke,
                width=self.stroke_width, dash=(5,3))
        else:
            r = math.hypot(a[0] - b[0], a[1] - b[1])
            self.preview_id = self.canvas.create_oval(a[0]-r,a[1]-r,a[0]+r,a[1]+r,
                outline=self.stroke, width=self.stroke_width, dash=(5,3))

    def hit_test(self, p):
        # Topmost object wins. Use a forgiving bounding-box hit region.
        for i in range(len(self.objects)-1, -1, -1):
            x1,y1,x2,y2 = bounds(self.objects[i])
            if x1 <= p[0] <= x2 and y1 <= p[1] <= y2:
                return i
        return None

    def delete_selected(self):
        if not self.selected: return
        self.objects = [o for i,o in enumerate(self.objects) if i not in self.selected]
        self.selected.clear()
        self.redraw()

    def redraw(self):
        self.canvas.delete("all")
        w, h = max(1,self.canvas.winfo_width()), max(1,self.canvas.winfo_height())
        for x in range(0, w, 40): self.canvas.create_line(x,0,x,h,fill=GRID)
        for y in range(0, h, 40): self.canvas.create_line(0,y,w,y,fill=GRID)
        for i, obj in enumerate(self.objects):
            self.draw_object(obj)
            if i in self.selected:
                x1,y1,x2,y2 = bounds(obj)
                self.canvas.create_rectangle(x1,y1,x2,y2,outline=ACCENT,dash=(3,3))
        if self.curve_points:
            for p in self.curve_points:
                self.canvas.create_oval(p[0]-4,p[1]-4,p[0]+4,p[1]+4,fill=ACCENT,outline="")
            if len(self.curve_points) >= 2:
                self.canvas.create_line(*self.curve_points[0],*self.curve_points[1],
                                        fill=ACCENT,dash=(3,3))

    def draw_object(self, obj):
        color, width = obj.get("stroke", DEFAULT_STROKE), obj.get("width", DEFAULT_WIDTH)
        if obj["type"] == "line":
            self.canvas.create_line(*obj["start"], *obj["end"], fill=color, width=width,
                                    capstyle=tk.ROUND)
        elif obj["type"] == "circle":
            x,y = obj["center"]; r=obj["radius"]
            self.canvas.create_oval(x-r,y-r,x+r,y+r,outline=color,width=width)
        elif obj["type"] == "curve":
            pts = sample_quadratic(obj["start"],obj["control"],obj["end"])
            flat = [v for p in pts for v in p]
            self.canvas.create_line(*flat,fill=color,width=width,smooth=True,
                                    splinesteps=24,capstyle=tk.ROUND)

    def _svg(self, objects):
        if not objects:
            return '<svg xmlns="http://www.w3.org/2000/svg" width="800" height="600" viewBox="0 0 800 600"/>\\n'
        all_pts = [p for o in objects for p in obj_points(o)]
        minx=min(p[0] for p in all_pts); miny=min(p[1] for p in all_pts)
        maxx=max(p[0] for p in all_pts); maxy=max(p[1] for p in all_pts)
        pad=24
        x0,y0=min(0,minx-pad),min(0,miny-pad)
        width=max(1,maxx+pad-x0); height=max(1,maxy+pad-y0)
        lines=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{width:g}" height="{height:g}" viewBox="{x0:g} {y0:g} {width:g} {height:g}">']
        for o in objects:
            c=o.get("stroke",DEFAULT_STROKE); sw=o.get("width",DEFAULT_WIDTH)
            common=f'stroke="{c}" stroke-width="{sw:g}" fill="none" stroke-linecap="round" stroke-linejoin="round"'
            if o["type"]=="line":
                x1,y1=o["start"]; x2,y2=o["end"]
                lines.append(f'<line x1="{x1:g}" y1="{y1:g}" x2="{x2:g}" y2="{y2:g}" {common}/>')
            elif o["type"]=="circle":
                x,y=o["center"]
                lines.append(f'<circle cx="{x:g}" cy="{y:g}" r="{o["radius"]:g}" {common}/>')
            elif o["type"]=="curve":
                x1,y1=o["start"]; cx,cy=o["control"]; x2,y2=o["end"]
                lines.append(f'<path d="M {x1:g} {y1:g} Q {cx:g} {cy:g} {x2:g} {y2:g}" {common}/>')
        lines.append("</svg>")
        return "\\n".join(lines)+"\\n"

    def export_svg(self, objects=None):
        objects = self.objects if objects is None else objects
        path = filedialog.asksaveasfilename(defaultextension=".svg",
            filetypes=[("SVG vector image","*.svg")], title="Export SVG")
        if not path: return
        try:
            with open(path,"w",encoding="utf-8") as f: f.write(self._svg(objects))
            self.status.set(f"SVG exported: {path}")
        except OSError as e: messagebox.showerror("Export failed",str(e))

    def export_selection(self):
        if not self.selected:
            messagebox.showinfo("Nothing selected","Select one or more objects first.")
            return
        self.export_svg([o for i,o in enumerate(self.objects) if i in self.selected])

    def save_project(self):
        path = self.project_path or filedialog.asksaveasfilename(defaultextension=".draw.json",
            filetypes=[("Drawer project","*.draw.json"),("JSON","*.json")])
        if not path: return
        try:
            with open(path,"w",encoding="utf-8") as f:
                json.dump({"format":"drawer-project","version":PROJECT_VERSION,
                           "objects":self.objects},f,indent=2)
            self.project_path=path
            self.status.set(f"Project saved: {path}")
        except OSError as e: messagebox.showerror("Save failed",str(e))

    def open_project(self):
        path=filedialog.askopenfilename(filetypes=[("Drawer project","*.draw.json *.json"),
                                                    ("JSON","*.json")])
        if not path:return
        try:
            with open(path,encoding="utf-8") as f: data=json.load(f)
            if data.get("format")!="drawer-project": raise ValueError("Not a Drawer project file.")
            self.objects=data.get("objects",[])
            self._validate_objects(self.objects)
            self.selected.clear(); self.project_path=path; self.redraw()
            self.status.set(f"Project opened: {path}")
        except Exception as e: messagebox.showerror("Open failed",str(e))

    def new_project(self):
        if self.objects and not messagebox.askyesno("New drawing","Discard the current drawing?"):
            return
        self.objects=[]; self.selected.clear(); self.project_path=None; self.redraw()

    def _validate_objects(self, objects):
        for o in objects:
            if o.get("type") not in ("line","circle","curve"):
                raise ValueError("Project contains an unsupported object.")
            if o["type"]=="line" and not all(k in o for k in ("start","end")):
                raise ValueError("Invalid line object.")
            if o["type"]=="circle" and not all(k in o for k in ("center","radius")):
                raise ValueError("Invalid circle object.")
            if o["type"]=="curve" and not all(k in o for k in ("start","control","end")):
                raise ValueError("Invalid curve object.")

    def import_svg(self):
        path=filedialog.askopenfilename(filetypes=[("SVG files","*.svg"),("All files","*.*")])
        if not path:return
        try:
            tree=ET.parse(path); root=tree.getroot()
            imported=[]
            for el in root.iter():
                tag=el.tag.split("}")[-1]
                stroke=el.attrib.get("stroke",DEFAULT_STROKE)
                width=parse_number(el.attrib.get("stroke-width",DEFAULT_WIDTH),DEFAULT_WIDTH)
                if tag=="line":
                    imported.append({"type":"line",
                        "start":[parse_number(el.get("x1")),parse_number(el.get("y1"))],
                        "end":[parse_number(el.get("x2")),parse_number(el.get("y2"))],
                        "stroke":stroke,"width":width})
                elif tag=="circle":
                    imported.append({"type":"circle",
                        "center":[parse_number(el.get("cx")),parse_number(el.get("cy"))],
                        "radius":parse_number(el.get("r")),"stroke":stroke,"width":width})
                elif tag=="ellipse":
                    # Preserve ellipse as a chain of 48 editable line segments.
                    cx,cy=parse_number(el.get("cx")),parse_number(el.get("cy"))
                    rx,ry=parse_number(el.get("rx")),parse_number(el.get("ry"))
                    prev=(cx+rx,cy)
                    for n in range(1,49):
                        a=2*math.pi*n/48; nxt=(cx+rx*math.cos(a),cy+ry*math.sin(a))
                        imported.append({"type":"line","start":list(prev),"end":list(nxt),
                                         "stroke":stroke,"width":width}); prev=nxt
                elif tag=="path" and el.get("d"):
                    imported.extend(parse_path_data(el.get("d"),stroke,width))
            if not imported:
                messagebox.showinfo("Import SVG","No supported line, circle, ellipse, or path elements were found.")
                return
            # Keep SVG coordinates intact; imported items become normal editable objects.
            self.objects.extend(imported)
            self.selected=set(range(len(self.objects)-len(imported),len(self.objects)))
            self.redraw()
            self.status.set(f"Imported {len(imported)} editable object(s) from {path}")
        except Exception as e: messagebox.showerror("Import failed",str(e))


def main():
    root=tk.Tk()
    Drawer(root)
    root.mainloop()


if __name__=="__main__":
    main()
