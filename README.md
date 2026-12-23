# 龙族动画化 · 前传《哀悼之翼》

从改编、线稿分镜、三渲二美术到灰模预演、声音和剪辑，按同一个场号和镜号交接。这里保留了全片的技术排期，能直接查到一镜从哪一帧开始、用了什么焦距、改时长后声音落在哪里。

[灰模与制作要求](docs/camera/) · [服化道图鉴](docs/gallery/) · [续作清单](docs/next-steps.md) · [制作手册](docs/workflow.md) · [离线总览](examples/film/index.html) · [数据与 Blender](docs/tools.md) · [交接模板](templates) · [试镜记录](docs/review.md)

## 直接看

[7分30秒灰模视频](https://github.com/cnxxxw/Longzu/releases/download/camera-previs-v001/Longzu-Previs-0730.mp4) · [镜头组发行附件](https://github.com/cnxxxw/Longzu/releases/tag/camera-previs-v001) · [接拍要求](docs/camera/制作要求.md) · [02-03彩色试片视频](docs/camera/preview/彩色/02-03.mp4) · [试片记录](docs/camera/02-03_彩色试片.md)

查角色、服装、化妆和道具，下载仓库后打开 `docs/gallery/index.html`。点图看大图，也能从道具或场次反查人物和镜头。

下载仓库后，用浏览器打开 `examples/film/index.html`，无需联网。点场号进入逐镜，点镜号看相机和视点。声音页保留原计划和预演估算。GitHub 文件页仅显示源码，可下载单个 HTML 后打开。

| 范围 | 场 | 镜 | 计划 | 灰模与机位顺接 |
|---|---:|---:|---:|---:|
| 第一幕 | 8 | 71 | 05:13 | 06:18 |
| 第2至9章 | 39 | 680 | 49:47 | 49:47 |
| 全片 | 47 | 751 | 55:00 | 56:05 |

以上时长为分、秒。帧率为24fps。第一幕至03-02已有灰模，13场157镜，合计12分40秒，待审。发行页视频到02-01为止，长7分30秒。03-03、03-05、03-07已有动作预览，后两场待审。03-04至09-04其余各场已出定帧，整场未渲。全片顺接多出1560帧，集中在第一幕第2至8场。751镜中含4个黑场。后续680镜中，45镜有对应格，48镜待补参考格，584镜待补格，3镜为黑场。镜头表记录制作进度，成片时长待定。

## 角色头部制作与研发

| SOAP 头模制作 | 自研三维头部生成模型 |
|---|---|
| [高模与六视图验收](docs/head-model.md) | [研发计划与实验结果](docs/head-generation.md) |
| 昂热 v001 已发布，风格待审 | 首轮合成形变验证完成，下一步做跨角色对照 |

## 昂热头部高模 v001

[下载 Blender 工程、审阅图和训练素材](https://github.com/cnxxxw/Longzu/releases/tag/19e-v001) · [形态键与六视图验收](docs/head-model.md) · [8轮实验](examples/head19/experiments.csv)

高模含615834个三角面。强拟合 A 平均夹角10.69°，默认分区拟合 B 为14.14°。两版均未达到5°以下，风格待审。下载模型包后解压，打开 `index.html` 对照原画和灰模。

## 跑一遍

Python 3.9 或更高版本，核心工具只用标准库。开发和测试无需登录外部服务。

```sh
git clone https://github.com/cnxxxw/Longzu.git
cd Longzu
python3 pipeline.py examples/demo -o build/demo
python3 pipeline.py examples/film -o build/film
python3 tools/normal_gate.py
python3 -m unittest discover -s tests
```

打开 `build/film/index.html`。同目录的 `scenes.csv`、`shots.csv`、`cues.csv` 分别交给制片、镜头、声音。用自己的片子试时，复制 [四镜示例](examples/demo) 到新目录，替换三张输入表，再运行同一命令。输出目录单独指定，同名输出会覆盖。

## 从一镜开始

- [场次和时长](examples/film/scenes.csv)　47场、16个布景编号。按场看差值，找出需要重剪的段落。
- [镜头与机位](examples/film/shots.csv)　747个有效机位，另有4个黑场。坐标沿用各布景工作空间。
- [配乐与留白](examples/film/cues.csv)　19段配乐、3段场内音乐、11段留白。音乐计划合计17分57秒。
- [预演工具](tools/cameras.py)　按场生成 Blender 相机、切点和首尾关键帧，另起进程复开检查。
- [角色检查](tools/asset_check.py)　盘点网格、骨架和形态键，对照共享身体的拓扑和局部坐标。
