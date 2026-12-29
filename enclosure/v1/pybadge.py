"""PyBadge (4200) geometry in mm, from Adafruit's published board and CAD files.

Viewed from the BACK of the board, USB edge up: x is right, y is up, and z points
out of the back. The origin is the bottom-left corner of the PCB's front face.
So the screen and buttons have negative z.
"""
WIDTH, HEIGHT, THICKNESS, CORNER_R = 85.725, 54.1, 1.6, 3.05
HOLES = [(3.81, 3.94), (81.915, 3.94), (3.81, 50.29), (81.915, 50.29)]
HOLE_D = 3.0

# name: (x0, y0, z0, x1, y1, z1)
FRONT = {
    "screen": (16.43, 11.53, -3.0, 63.03, 45.93, 0),
    "left": (75.15, 27.46, -5.0, 85.25, 37.56, 0),
    "right": (64.61, 27.46, -5.0, 74.71, 37.56, 0),
    "down": (69.88, 22.13, -5.0, 79.98, 32.23, 0),
    "up": (69.88, 32.80, -5.0, 79.98, 42.90, 0),
    "b": (9.81, 25.53, -5.0, 15.84, 34.54, 0),
    "a": (2.13, 30.42, -5.0, 8.16, 39.43, 0),
    "select": (68.70, 47.40, -5.0, 77.72, 53.44, 0),
    "start": (8.25, 47.40, -5.0, 17.27, 53.44, 0),
    "leds": (23.65, 4.73, -1.2, 62.07, 8.23, 0),
}
BACK = {
    "usb": (38.46, 49.11, 1.35, 47.26, 54.71, 4.35),
    "switch": (53.82, 48.84, 0.97, 61.80, 55.03, 2.98),
}
