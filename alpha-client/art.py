"""Original vector art for the client. No game assets are needed."""
import random

MINT = "#62f5c2"
LILAC = "#b8a3ff"
BLUE = "#82caff"


def cube(canvas, x, y, r, colors, tag="", gap=0):
    """An isometric cube with optional inset tiles."""
    a = r * 0.56
    faces = [
        ((x, y - 2*a), (r, a), (-r, a)),
        ((x - r, y - a), (r, a), (0, 2*a)),
        ((x, y), (r, -a), (0, 2*a)),
    ]
    n = 3 if gap else 1
    for (origin, u, v), color in zip(faces, colors):
        def point(i, j):
            return (origin[0] + (i*u[0] + j*v[0])/n, origin[1] + (i*u[1] + j*v[1])/n)
        for i in range(n):
            for j in range(n):
                canvas.create_polygon(point(i+gap, j+gap), point(i+1-gap, j+gap),
                                      point(i+1-gap, j+1-gap), point(i+gap, j+1-gap),
                                      fill=color, outline="", tags=tag)


def landscape(c, width, height, mode):
    c.delete("all")
    rng = random.Random(39)
    x, y = int(width * .755), int(height * .445)
    # Midnight sky with a radial glow behind the puzzle.
    for i in range(90, 0, -1):
        t = (1 - i / 90) ** 2
        color = "#%02x%02x%02x" % (24+int(101*t), 23+int(63*t), 57+int(193*t))
        c.create_oval(x-i*5, y-i*4, x+i*5, y+i*4, fill=color, outline="")
    for _ in range(110):
        px, py = rng.randint(int(width*.44), width), rng.randint(0, height)
        size = rng.choice([1, 1, 1, 2])
        c.create_rectangle(px, py, px+size, py+size, fill=rng.choice(["#645897", "#ada6ec"]), outline="")
    for dx, dy in [(-165, -58), (116, -90), (154, 34), (-107, 33), (-51, -89)]:
        c.create_line(x+dx-4, y+dy, x+dx+4, y+dy, fill="#dcd9ff")
        c.create_line(x+dx, y+dy-4, x+dx, y+dy+4, fill="#dcd9ff")
    horizon = height - 59
    for i, color in enumerate(("#4b4187", "#332e63", "#28244f")):
        points = [(width*.42, horizon)]
        for px in range(int(width*.45), width+41, 40):
            points.append((px, horizon - rng.randint(3, 76-23*i)))
        c.create_polygon(*points, (width+42, horizon), fill=color, outline="")
    c.create_rectangle(0, horizon, width, height, fill="#1c193c", outline="")
    for dx in range(-660, 661, 54):
        c.create_line(x+dx*.6, horizon, x+dx, height, fill="#433b76")
    for dy in (0, 5, 13, 26, 46):
        c.create_line(0, horizon+dy, width, horizon+dy, fill="#433b76")
    # Fade from the text panel into the landscape.
    c.create_rectangle(0, 0, width*.34, height, fill="#181739", outline="")
    for px in range(int(width*.34), int(width*.59), 2):
        t = max(0, (px/width - .34) * 4)
        c.create_rectangle(px, 0, px+2, height, fill="#181739", outline="",
                           stipple=("", "gray75", "gray50", "gray25", "gray12")[min(4, int(t*5))])
    palette = {
        "Alpha": ("#ceffec", MINT, "#159d96"),
        "Stable": ("#fff0cd", "#ffd091", "#df7846"),
        "Nightly": ("#ece6ff", LILAC, "#7752ef"),
        "Local": ("#d5f4ff", BLUE, "#3e76da"),
    }[mode]
    c.create_oval(x-85, horizon+6, x+85, horizon+22, outline="#575091", width=2)
    c.create_oval(x-53, horizon+10, x+53, horizon+18, fill="#0f102d", outline="")
    for dx, dy, r in [(-139, 21, 15), (135, -32, 19), (97, 61, 9), (-94, -73, 7)]:
        cube(c, x+dx, y+dy, r, ("#dacdff", "#9781fe", "#5846bc"))
    radius = min(108, height * .29, width * .10)
    cube(c, x, y, radius, ("#453373", "#262045", "#191838"), "puzzle")
    cube(c, x, y, radius, palette, "puzzle", .049)
