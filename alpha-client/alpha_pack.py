"""Optional gameplay pack for The Cube Beta's documented Python add-on API."""


def register(api):
    api.about(name="Alpha Pack", version="1.0", author="The Cube Alpha Client",
              description="Adds two shapes and a low-gravity meteor shower.")
    api.shape(name="Mint Prism", sides=6, size=29, weight=0.7, color=(85, 247, 201))
    api.shape(name="Violet Core", sides=4, size=38, weight=2.1, color=(150, 105, 255))
    api.event(name="Orbital Drift", duration=8, wind=-390, gravity_scale=0.22,
              spawn_count=9, banner="Orbital Drift • Catch the falling stars!",
              color=(85, 247, 201))
