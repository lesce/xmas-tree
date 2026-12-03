# Christmas in ASCII

A three-dimensional evergreen turns once every 36 seconds. Slashes and letters form the branches, round characters hang as glass baubles, and a winding string of lights sparkles under a five-point star. The snow, lights, and rotation share a seamless loop.

[Watch the 36-second animation](christmas-tree.mp4)
![View image](image.png)

## Run the animation

Launch the installed copy from this folder.

```sh
.venv/bin/python christmas_tree.py
```

Press **Space** to pause or resume and **Esc** to close. Resize the window to fit the scene.

To set up a fresh copy, run these commands with Python 3.12 installed.

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python christmas_tree.py
```

NumPy rotates and shades the branches and decorations. pygame-ce draws each visible character and its lighting. The animation uses a local font and needs no downloaded artwork.
