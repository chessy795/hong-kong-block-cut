# Hong Kong · Block Cut

A Minecraft-style remake of The Weeknd’s *Hong Kong* featuring Faye Wong. I used GPT-6.3 Astra to write the scene and camera scripts and rendered the film in Blender Cycles.

[Watch the remake](https://www.bilibili.com/video/BV1kiCRzEEwq/) · [Original MV](https://www.youtube.com/watch?v=hX9S94XsySk)

![Victoria Harbour at night, shot 33](images/central.jpg)

## Render Victoria Harbour

Open [Central.blend](scene/Central.blend) in Blender 4.5 LTS. Go to frame **2210** and press **F12**. The shot runs from frame 2194 to 2235.

For the colour grade shown above, save the 3240 × 2160 render as `raw.png` in the project root and run

```sh
python -m pip install -r requirements.txt
python grade.py 2210 raw.png central.png
```

The [shot list](data/shots.csv) covers all 72 shots. The [camera data](data/camera.csv) includes lens, shutter and position for each frame.
