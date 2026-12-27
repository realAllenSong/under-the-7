<h1 align="center">under-the-7</h1>

<p align="center">
  纽约皇后区，七号线高架桥下，雨后的一条街。这条街并不存在。<br/>
  钢架、列车、湿路面和每一盏灯，都由 Python 在 Blender 里搭出来。<br/>
  下载素材，渲染一帧，然后想改哪里就改哪里。
</p>

<p align="center">
  <b>3,315 行 Python，1380 万个多边形，没有用视频模型。</b><br/>
  540 帧 4K，在一台 M3 Max 笔记本上渲染了约九小时。
</p>

<p align="center">
  <a href="README.md">English</a> · <a href="#安装">安装</a> · <a href="#这条街是怎么搭的">怎么搭的</a> · <a href="CREDITS.md">素材署名</a>
</p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-AGPL--3.0-blue.svg" alt="许可：AGPL-3.0" /></a>
  <img src="https://img.shields.io/badge/Blender-5.2-orange" alt="Blender 5.2" />
  <a href="https://github.com/realAllenSong/under-the-7/actions/workflows/ci.yml"><img src="https://github.com/realAllenSong/under-the-7/actions/workflows/ci.yml/badge.svg" alt="CI" /></a>
</p>

<p align="center">
  <img src="docs/images/hero.webp" width="800" alt="同一条街：线框、白模、上色、亮灯，出租车驶过之后路面变湿" />
  <br/><sub>同一个固定镜头，一层一层加上去。每一层都是同一个场景渲染出来的，层与层之间的划变是剪辑。</sub>
</p>

---

整个场景都是普通的 Python 代码，用 Blender 的 Cycles 渲染器渲染。汽车、垃圾桶和消防栓是别人做的模型，店铺内景是照片，
作者都列在 [CREDITS.md](CREDITS.md)。

| | |
|---|---|
| ![路边](docs/images/kerb.jpg) | ![杂货店街角](docs/images/deli.jpg) |
| ![高架桥下](docs/images/tracks.jpg) | ![路口](docs/images/crossing.jpg) |

## 安装

需要 [Blender 5.2](https://www.blender.org/download/)、Python 3.11 或更新版本、`ffmpeg`，以及大约 1 GB 硬盘空间。

```bash
git clone https://github.com/realAllenSong/under-the-7.git
cd under-the-7
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python3 fetch_assets.py
```

`fetch_assets.py` 会从 Poly Haven 和 Hugging Face 上的 Objaverse 下载 107 个文件（556 MB），并按
[assets/manifest.json](assets/manifest.json) 逐个校验。Blender 装在别处的话，用环境变量 `BLENDER` 指定路径。

## 使用

```bash
python3 render.py still D 66                # 一张图，宽 1280
python3 render.py still D 66 --width 3840   # 和成片里一样的那一帧
python3 render.py film                      # 全部 540 帧，4K
python3 render.py stages                    # 制作过程的各个分层
```

四个镜头是 `C`（路边）、`A`（高架桥下）、`D`（杂货店街角）和 `B`（路口），机位和参数都写在 [render.py](render.py) 开头。
中途停掉也没关系，再运行一次会接着渲染。

全部渲染完之后，合成影片：

```bash
mkdir -p out
python3 finish/sound.py out/mix.wav
python3 finish/film.py out/film.mp4 out/mix.wav
python3 finish/making_sound.py out/mix.wav out/making.wav
python3 finish/making.py out/making.mp4 out/making.wav
```

## 这条街是怎么搭的

| 文件 | 作用 |
|---|---|
| [scene/scene.py](scene/scene.py) | 街道本身：楼房、店铺、招牌、高架桥、机位、灯光 |
| [scene/mats.py](scene/mats.py) | 材质：湿柏油、生锈的漆面钢材、砖墙、雨滴涟漪、玻璃 |
| [scene/street.py](scene/street.py) | 高架桥的零件：铆钉、钢梁、立柱、枕木；还有红绿灯 |
| [scene/train.py](scene/train.py) | 列车 |
| [scene/fleet.py](scene/fleet.py)、[scene/hero.py](scene/hero.py) | 把车模统一尺寸并摆放；驶过镜头的那辆 SUV |
| [finish/steady.py](finish/steady.py) | 去掉闪烁 |
| [finish/phone.py](finish/phone.py) | 让干净的渲染看起来像架在三脚架上的手机拍的 |
| [finish/making.py](finish/making.py) | 上面那个逐层搭建的镜头 |

对画面影响最大的有三点：

- **全程不用展 UV。** 材质按世界坐标投影，每个物体上的灰尘和锈迹都不重复。
- **闪烁就是每帧都在变的噪点。** 每一帧用不同的渲染噪点，再由 `steady.py` 把静止的像素在七帧之间取平均。机位固定，所以湿路面的位置可以直接算出来，
  一起平均，只避开雨滴涟漪。
- **太干净就显得假。** `phone.py` 会加上灯光的眩光、传感器噪点，以及手机提亮暗部的方式。

## 局限

- 只在 Apple 芯片的 macOS 上测试过。其他显卡会自动识别，但还没有人试过。
- 没有 macOS 字体时，店铺招牌会换成别的字体。
- 只有四个固定机位，换个方向会看到空荡荡的街。
- 移动的车灯照在湿路面上，仍有一点闪烁。
- 影片声音里的城市底噪和水滴来自 Apple 的音效库，不能转发。`sound.py` 可以用 `--city` 和 `--drip` 换成你自己的录音。

## 常见问题

**可以用在我自己的片子里吗？** 可以。画面里出现的模型和照片，请保留 [CREDITS.md](CREDITS.md) 里的署名。

**需要很强的电脑吗？** 渲染一张图不需要：在 M3 Max 上，1280 宽约 20 秒，4K 约一分钟。要渲染整部影片，请留出一个晚上。

**可以把代码用在闭源产品里吗？** 商业授权请写信到 song@entropinia.com。

## 许可

代码采用 [AGPL-3.0](LICENSE)：可以使用、修改和分享；分发它或基于它的作品时，需要以同样的许可公开源代码，并保留 [NOTICE](NOTICE) 里的署名。
模型、照片、贴图和声音各自沿用原来的许可（CC BY 或 CC0），见 [CREDITS.md](CREDITS.md)。
