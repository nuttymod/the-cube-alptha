"""Opt-in live install and real SDL smoke test in a disposable Alpha profile."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile


def check():
    sys.path.insert(0, str(Path.cwd()))
    import pygame
    import cube_core
    from cpe.performance import fast_enabled
    from the_cube_beta_summer import GameApp

    app = GameApp()
    client = app.nuttymod_client
    assert app.cpeloader.unlocked and client.root_ready()
    assert app._cube_build_mode_installed and app.custom_cube_enabled
    assert pygame.display.get_caption()[0] == "The Cube Alpha Client"
    assert not client.settings["optimizer"]
    original_toast = app.draw_toast
    original_update = cube_core.PhysicsWorld.update
    original_events = app.common_events
    frame = 0

    def key(code):
        pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=code, mod=0))

    def click(pos):
        pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=pos))

    # Exercise the real loading screen and its mandatory 50% pause in this test copy.
    assert not app.cpeloader.changes()
    pygame.time.set_timer(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN, mod=0), 250)
    assert app.fall_update_screen()
    pygame.time.set_timer(pygame.KEYDOWN, 0)
    pygame.event.clear()

    original_flip = pygame.display.flip

    def capture():
        original_flip()
        name = {1: "title", 3: "nuttymod", 8: "build"}.get(frame)
        if name and len(sys.argv) > 2:
            pygame.image.save(app.screen, str(Path(sys.argv[2]) / (name + ".png")))

    def drive():
        nonlocal frame
        frame += 1
        original_toast()
        if frame == 1:
            click((180, 406))  # Solo optimizer
        elif frame == 2:
            assert client.settings["optimizer"]
            key(pygame.K_F8)
        elif frame == 3:
            assert client.open
            key(pygame.K_F8)
        elif frame == 4:
            assert not client.open
            key(pygame.K_b)
        elif frame == 5:
            assert client.optimizer_active and fast_enabled()
            world = client.world
            assert world.space.iterations == 6 and world.cpe.particles.max_particles == 800
            assert world.cpe._fixed_step == 1/120
            assert world.cpe.motion_trails and world.cpe.snapshot()["backend"] == "series-2-ortain"
            assert app.common_events.__self__.enabled
            click((256, 256))
        elif frame == 6:
            assert len(client.world.entities) == 1
            assert client.world.cpe.particles.particles
            key(pygame.K_2)
            click((352, 256))
        elif frame == 7:
            assert [e.spec.name for e in client.world.entities.values()] == ["Build Block", "Build Ball"]
            key(pygame.K_3)
            key(pygame.K_r)
            click((480, 352))
        elif frame == 8:
            build = app.common_events.__self__
            assert len(build.pieces) == 3
            assert build.pieces[-1][2] == ((480, 307), (480, 397))
            key(pygame.K_z)
        elif frame == 9:
            assert len(app.common_events.__self__.pieces) == 2
            key(pygame.K_ESCAPE)
        elif frame == 10:
            assert not app.common_events.__self__.enabled
            client.activate("optimizer")
            assert not client.optimizer_active and not fast_enabled()
            assert client.world.space.iterations == 20
            client.activate("optimizer")
            key(pygame.K_ESCAPE)
        else:
            raise AssertionError("Unexpected extra frame")

    app.draw_toast = drive
    pygame.display.flip = capture
    assert app.main_menu() == "single" and frame == 4
    app.run_simulation()
    assert frame == 10 and app.common_events is original_events
    assert cube_core.PhysicsWorld.update is original_update and not fast_enabled()
    assert client.settings["optimizer"] and not client.optimizer_active
    pygame.quit()
    print("Passed title, F8, optimizer, Ortain, block, ball, beam, undo, exit and physics restoration.")


if __name__ == "__main__":
    if sys.argv[1:] and sys.argv[1] == "--check":
        check()
    else:
        import mod_profile
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            game = mod_profile.install(root, print, allow_unlock=True)
            captures = [str(Path(sys.argv[1]).resolve())] if len(sys.argv) > 1 else []
            subprocess.run([str(mod_profile.interpreter(root)), str(Path(__file__).resolve()), "--check", *captures],
                           cwd=game.parent, timeout=60, check=True,
                           env=dict(os.environ, SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy"))
