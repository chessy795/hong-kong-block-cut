# Hong Kong · Block Cut

**用 GPT-6.3 Astra 和 Blender 重制 The Weeknd《Hong Kong》MV｜我的世界风格**

第 33 个镜头，维多利亚港。打开 [Central.blend](scene/Central.blend)，把时间轴拖到第 2210 帧，就能从渡轮上方看到中银大厦。试着换一支镜头、降低机位，或把岸边的灯熄掉，再观察水面。

![第 2210 帧，维港夜景与中银大厦](images/central.jpg)

## 这个工程能做什么

- [Central.blend](scene/Central.blend) 保留了这一镜的 2,779 个物体、动画、摄影机和灯光。帧范围为 2194 至 2235，包含首尾两帧。
- [grade.py](grade.py) 读取这一镜的 Blender 原始渲染，处理灯光晕染、色彩、暗角和颗粒。上图是调色后的成片截图。
- [镜头表](data/shots.csv) 记录全片的 72 个画面镜头、4 张片头卡和首尾黑场。[摄影机表](data/camera.csv) 给出对应的焦距、快门、焦点、位置和朝向。
- [check.py](check.py) 用 Python 标准库检查工程文件和镜头表。只看场景可直接用 Blender 打开。

这是一支非官方同人动画。方块风格来自三维建模。GPT-6.3 Astra 在 Codex 中协助编写生成场景、控制机位和检查成片的程序。画面由本地 Blender Cycles 渲染。完整 MV 和原曲均未收录。

## Render the harbour shot

Open the scene in Blender 4.5 LTS, select frame 2210 and press F12. The camera spans 42 frames at 24000/1001 fps. To render from the command line, run this from the repository root with Blender on PATH.

```sh
blender --background --factory-startup --disable-autoexec "scene/Central.blend" -o "//../renders/raw-####" -F PNG -f 2210 -- --cycles-device CPU
```

The Blender camera produces an ungraded PNG. The optional colour pass was tested with Python 3.13. Use a fresh virtual environment. Keep the render at 3240 × 2160, since the glow positions are calibrated to that gate. Supply a new output filename on each run.

```sh
python check.py
python -m pip install -r requirements.txt
python grade.py 2210 renders/raw-2210.png renders/central-2210.png
```

A new render may differ slightly across devices. On the original raw frame, the included colour pass reproduced the full-size graded image pixel for pixel before video compression. The released film used Blender 4.5.10 LTS and an AMD Radeon RX 6800 XT. The standalone scene was also tested on a CPU.

## Read the camera data

Frame indices start at zero. The film has 5,344 presentation frames. Its 4,678 primary images include intentional holds adding 666 positions to the edit. The 30 reverse views at frames 4588 through 4617 overlap the picture during a dissolve. Filter the camera table to `Layer=main` for one row per screen frame. `Exposure` points to the source image for a held frame. Lens values are settings from the reconstructed Blender cameras, fitted to the supplied reference.

For another example, look up frame 2452. The bonnet camera holds on the red car as the tower reflection moves through the paint. Its 1.128-frame shutter corresponds to about 47 ms. The camera table includes this move. Only the Central harbour set is bundled here.

## Credits

The original [Hong Kong (feat. 王菲季候風)](https://www.youtube.com/watch?v=hX9S94XsySk) music video by The Weeknd supplied the visual reference. This fan project is independent of the artists, Mojang, Microsoft, OpenAI and the Blender Foundation. This sample contains no soundtrack or original video frames.
