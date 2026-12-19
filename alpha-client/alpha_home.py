"""Alpha Client title menu loaded through the CPELoader profile."""
import math
import random

import pygame

MINT = (98, 245, 194)
WHITE = (244, 244, 255)
LILAC = (180, 166, 255)
MUTED = (168, 174, 211)
INK = (12, 14, 31)
TITLE = "The Cube Alpha Client"


def backdrop(size):
    """Cache the sky, distant stars and perspective grid once per menu visit."""
    sky = pygame.Surface(size).convert()
    sky.fill(INK)
    for r in range(590, 0, -3):
        t = (1 - r / 590) ** 2
        pygame.draw.circle(sky, (12 + int(95*t), 14 + int(62*t), 31 + int(212*t)), (784, 340), r)
    rng = random.Random(23)
    for _ in range(148):
        x, y = rng.randrange(450, 1100), rng.randrange(16, 498)
        pygame.draw.circle(sky, rng.choice([(87, 87, 141), LILAC]), (x, y), rng.choice([1, 1, 2]))
    for y, color in ((475, (59, 52, 119)), (504, (36, 33, 82)), (530, (24, 23, 55))):
        points = [(x, y - rng.randrange(12, 75)) for x in range(475, 1190, 65)]
        pygame.draw.polygon(sky, color, [(405, 540), *points, (1100, 540)])
    pygame.draw.rect(sky, (19, 18, 44), (0, 540, 1100, 180))
    for offset in range(-850, 851, 50):
        pygame.draw.line(sky, (51, 45, 95), (790+offset*.44, 540), (790+offset, 720))
    for step in range(11):
        pygame.draw.line(sky, (51, 45, 95), (0, 540+step**2*2), (1100, 540+step**2*2))
    fade = pygame.Surface((615, 720), pygame.SRCALPHA)
    fade.fill(INK)
    for x in range(380, 615):
        pygame.draw.line(fade, (*INK, int((615-x)*255/235)), (x, 0), (x, 720))
    sky.blit(fade, (0, 0))
    return sky


def puzzle(screen, seconds):
    """Project three tiled faces with a floating, gently turning camera angle."""
    angle = math.pi/4 + math.sin(seconds*.72)*.28
    u = pygame.Vector2(math.cos(angle), math.sin(angle)*.47)*213
    v = pygame.Vector2(-math.sin(angle), math.cos(angle)*.47)*213
    down = pygame.Vector2(0, 188)
    center = pygame.Vector2(784, 323+math.sin(seconds*1.6)*9)
    top = center - (u+v+down)/2
    for r, color in ((166, (85, 76, 167)), (135, (46, 42, 97)), (91, (110, 103, 201))):
        pygame.draw.ellipse(screen, color, (784-r, 552-r//7, 2*r, 2*r//7), 2)
    for origin, a, b, color in (
        (top, u, v, (196, 255, 239)),
        (top+v, u, down, MINT),
        (top+u, v, down, (30, 160, 155)),
    ):
        pygame.draw.polygon(screen, INK, [origin, origin+a, origin+a+b, origin+b])
        for i in range(3):
            for j in range(3):
                p = origin + a*((i+.035)/3) + b*((j+.035)/3)
                tile = [p, p+a*.31, p+(a+b)*.31, p+b*.31]
                pygame.draw.polygon(screen, color, tile)
                pygame.draw.aalines(screen, color, True, tile)
    for i in range(9):
        t = i*math.tau/9 + seconds*.35
        x, y = round(784 + 213*math.cos(t)), round(321 + 102*math.sin(t) - 80*math.cos(t))
        if math.sin(t) > 0 or abs(x-784) > 155:
            pygame.draw.circle(screen, LILAC, (x, y), 4 if i % 3 else 7)


def home(app, original_menu):
    client = app.nuttymod_client
    sky = backdrop(app.screen.get_size())
    fonts = {size: pygame.font.Font(None, size) for size in (22, 26, 32, 60, 95)}
    buttons = [pygame.Rect(62, 265+i*60, 345, 49) for i in range(6)]
    selected = 0

    def text(value, size, x, y, color=WHITE):
        app.screen.blit(fonts[size].render(value, True, color), (x, y))

    while True:
        events = pygame.event.get()
        if not app.common_events(events):
            return "quit"
        choice = None
        for event in events:
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    return "quit"
                if event.key in (pygame.K_UP, pygame.K_DOWN, pygame.K_TAB):
                    selected = (selected + (-1 if event.key == pygame.K_UP else 1)) % len(buttons)
                elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                    choice = selected
                elif event.key == pygame.K_b:
                    choice = 1
            elif event.type in (pygame.MOUSEMOTION, pygame.MOUSEBUTTONDOWN):
                for i, rect in enumerate(buttons):
                    if rect.collidepoint(event.pos):
                        selected = i
                        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                            choice = i
        if choice is not None:
            app.play_click()
            if choice == 0:
                return "single"
            if choice == 1:
                # The upstream hook installs its event handler when solo play starts.
                pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_b, mod=0))
                return "single"
            if choice == 2:
                client.activate("optimizer")
            if choice == 3:
                client.open = True
                client.tab = "CPE Basic"
            if choice == 4:
                return original_menu()
            if choice == 5:
                return "quit"

        app.screen.blit(sky, (0, 0))
        puzzle(app.screen, pygame.time.get_ticks()/1000)
        text("CUBE BETA    /    6.4.3 NIGHTLY.3", 22, 65, 86, LILAC)
        text("THE CUBE", 95, 60, 116)
        text("ALPHA CLIENT", 60, 64, 190, MINT)
        names = ("Solo sandbox", "Build Mode", "Solo optimizer", "NuttyMod settings", "Cube Beta menu", "Quit")
        keys = ("", "B", "ON" if client.settings["optimizer"] else "OFF", "F8", "", "ESC")
        for i, rect in enumerate(buttons):
            active = selected == i and not client.open
            pygame.draw.rect(app.screen, MINT if active else (33, 34, 61), rect, border_radius=10)
            text(names[i], 32, rect.x+18, rect.y+14, INK if active else WHITE)
            text(keys[i], 22, rect.right-54, rect.y+18, INK if active else LILAC)
        text("CPE SERIES 2   /   ORTAIN", 26, 678, 613, MINT)
        text("NuttyMod 1.0.2    +    Build Mode 1.0", 22, 653, 643, MUTED)
        text("Optimizer trades precision and particles for speed.", 22, 64, 649, MUTED)
        app.draw_toast()
        pygame.display.flip()
        app.clock.tick(30 if client.settings["optimizer"] else 60)


def on_load(app, userdata):
    app.cpeloader.require_flash()
    if not (app.nuttymod_client.root_ready() and app._cube_build_mode_installed and app.custom_cube_enabled):
        raise RuntimeError("Alpha needs NuttyMod Root, Root Mode, Build Mode and Ortain.")
    original = app.main_menu
    app.main_menu = lambda: home(app, original)
    # Leave space for the Root Mode overlay, the build toolbar and its help strip.
    base_hud = app.draw_game_hud
    def hud(shape_count, energy, event, peer, *args):
        base_hud(shape_count, energy, event, peer, *args)
        if peer is not None:
            return
        pygame.draw.rect(app.screen, INK, (0, 0, 730, 64))
        app.screen.blit(app.font.render("ALPHA", True, MINT), (304, 18))
        stats = f"{shape_count} SHAPES    /    {energy} ENERGY"
        app.screen.blit(app.small.render(stats, True, WHITE), (419, 22))
        pygame.draw.rect(app.screen, INK, (0, 673, 1100, 47))
        build = getattr(app.common_events, "__self__", None)
        if not getattr(build, "enabled", False):
            help_text = "Click to spawn   /   Drag to throw   /   B  Build   /   C  Clear   /   E  Event   /   Esc  Menu"
            label = app.small.render(help_text, True, WHITE)
            app.screen.blit(label, label.get_rect(center=(550, 696)))
    app.draw_game_hud = hud
    app.custom_cube_name = TITLE
    pygame.display.set_caption(app.nuttymod_root_settings["game"]["title"])
