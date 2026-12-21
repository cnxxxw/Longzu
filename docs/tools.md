# 技术表和工具

[返回总览](../README.md)　[四镜示例](../examples/demo)　[全片数据](../examples/film)

## 三张输入表

CSV 编码使用 UTF-8，表头和列序沿用示例。24fps，单位为帧，区间为 `[in, out)`。所有数据按行读取，程序不按镜号重新排序。

| 文件 | 字段 | 规则 |
|---|---|---|
| scenes.csv | scene, plan_frames, sets | 场号如01-01，计划帧数为正整数，多个SET编号用空格分开 |
| shots.csv | scene, shot, frames | 镜号以所属场号开头，后接-SH和3至4位数字，帧数为正整数 |
| shots.csv | board | preview 预演、matched 对应格、reference 参考格待补、missing 待补格、black 黑场 |
| shots.csv | lens_mm, sensor_mm | 焦距和传感器宽度，单位mm |
| shots.csv | cam_from, cam_to, look_from, look_to | 机位和视点的起止XYZ，各列用空格分隔三个数，单位米。黑场后六列留空 |
| cues.csv | cue, kind, plan_in, plan_out | M开头的score配乐或source场内音乐，S开头的silence留白，无声音计划时保留表头 |

`pipeline.py` 逐场累加计划帧，逐镜累加顺接帧，生成两条时间线。`delta` 为该场顺接时长减计划时长。声音每个端点按所在场换算，结果按帧四舍五入。

```text
顺接端点 = 场顺接入点 + round_half_up((计划端点 - 场计划入点) × 场顺接长度 / 场计划长度)
```

时码为时、分、秒、帧。输入缺场、镜号重复、机位重合、声音出界等会中止生成。需要另查镜头内容、动作、布景坐标、声音重叠和发行授权。表格软件中请把场号按文本导入。

## 从原项目表抽取

`tools/extract.py` 适配本项目的中文表头。按下列顺序提供文件，目标目录应为新目录。抽取后运行检查，并人工检查待发布的实际文件。

```sh
python3 tools/extract.py private/plan.csv private/sets.csv private/preview.csv private/design.csv private/music.csv build/input
python3 pipeline.py build/input -o build/review
```

| 位置 | 来源 | 使用列 |
|---|---|---|
| 1 | 分场时码 v002 | 场号、帧数_24fps |
| 2 | 分场交接表 v001 | 场号、场景编号 |
| 3 | 第一幕灰模预演 v003 | 场号、镜号、入点帧_含、出点帧_不含、帧数_24fps、焦距mm、传感器宽度mm、机位起点XYZ米、机位终点XYZ米、视点起点XYZ米、视点终点XYZ米 |
| 4 | 第2至9章逐镜设计 v001 | 同第3项，另读分镜状态 |
| 5 | 音乐执行表 v001 | 段号、用途、入点_时分秒、出点_时分秒 |

预演表与机位设计表分别检查内部连续性，拼接用镜长。原始表中的人物、对白、提示词和文件路径不参与生成。公开样例可独立运行。

## Blender 相机

以下命令在有 Blender 的工作机执行。先用小样例生成机位工程，再用独立进程读盘核对。这里的适配脚本已检查 Python 数据处理，Blender 内运行和复开仍待实测。

```sh
python3 pipeline.py examples/demo -o build/demo
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P tools/cameras.py -- build/demo/shots.csv --save build/demo/cuts.blend
blender -b --factory-startup --disable-autoexec build/demo/cuts.blend --python-exit-code 1 -P tools/cameras.py -- build/demo/shots.csv --verify
```

生成和复核可同时指定相同的 `--scene 01-02`，本场首帧归零。建议逐场使用。脚本要求后台空白工程与新文件名。镜头按16∶9、水平传感器、相机本地负Z朝向，首尾关键帧放在入点和出点前一帧，单帧镜头取起点。中间运动沿用 Blender 默认插值。程序记录对焦距离，景深默认关闭。

复核检查帧率、范围、切点、焦距、传感器和首尾位姿。布景、角色和完整曲线需另接。`BLACK_` 标记只占时，渲染时仍可能看到上一机位，合成或剪辑时按帧表补黑。

## Blender 角色验收

```sh
blender -b --factory-startup --disable-autoexec private/character.blend --python-exit-code 1 -P tools/asset_check.py -- --body Body --require Base Dressed
```

把 Body 换成身体的网格数据名，Base 和 Dressed 换成素体与着装的场景名。省略 `--require` 仅盘点。读取原始网格的顶点、面、形态键数量和局部几何摘要。修头发前后对照身体、脸和衣服的摘要。身体共用检查按场景内的网格数据名匹配，外链同名数据需另核对。变换、修改器、权重、形态键内容和材质另做人工复检。检查结果含内部对象名，留在工作区。

## 更新公开样例

```sh
python3 pipeline.py examples/film -o build/film
cp build/film/index.html examples/film/index.html
python3 -m unittest discover -s tests
```

测试会核对公开 HTML 与当前输入表能否生成相同结果。变更片长时同步修改预期值和说明，保留变更记录。
