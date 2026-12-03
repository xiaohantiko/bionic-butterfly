# 地面夹具 · Blender 可编辑模型

已将前一版地面试验夹具制作成原生 Blender 文件：[Butterfly-V3-Bench.blend](Butterfly-V3-Bench.blend)。可单独打开，不依赖外部贴图或字体。使用本机 Blender 5.1.2 制作，四个打印件的原始网格与已交付 STL 对应。

![装配预览](assembly-render.png)

## 打开后怎么看

1. 默认是 `01_Assembly` 装配场景。四个实际零件各自独立，可以单独选择、隐藏，按 `Tab` 进入网格编辑。
2. 下方时间轴第 **1 帧/120 帧为装配，第60帧为分解**。按空格播放装配与分解展示；这只是展示动画，不是受力或运动仿真。
3. 顶部场景选择器切换到 `02_Parts`，可看四件按打印方向分开放置的模型。两个场景共享零件网格，修改一个场景中的顶点会同时影响另一个。
4. 选择 `CTRL_Assembly`，在“对象属性→自定义属性”中调整 `plate_height_mm`，范围26–54 mm，默认40 mm。`explode` 已有动画，直接跳第60帧查看分解最方便。

模型数据为米制，显示单位设为毫米：底座为 **120×100×8 mm**。本机 Blender 5.1 在切换场景时可能将离开场景的长度显示改回米，实际网格尺寸不变；如需恢复显示，在“场景属性→单位→长度”选择毫米即可，**不用缩放物体**。

## 哪些对象是真实设计件

| 集合 | 内容 |
|---|---|
| `01 / PRINT PARTS` | 底座、立架、安装板、压条，四个已定尺寸的打印件 |
| `02 / REFERENCES` | 橙色透明20×8×18 mm静止主体占位；不是最终选定舵机，不包含转轴、线束、翼根和翼扫掠 |
| `03 / HARDWARE` | M3螺栓、螺母、垫片的装配示意，未建螺纹，不代表已验收的商品五金 |
| `90 / STUDIO` | 拍摄地面、相机和灯光，不属于夹具 |

![分解预览](exploded-render.png)

## 尺寸与打印文件

| 零件 | STL局部尺寸 |
|---|---|
| base 底座 | 120×100×8 mm |
| riser 立架 | 76×36×110 mm |
| plate 安装板 | 68×80×6 mm |
| clamp_bar 压条 | 42×8×4 mm |

四个网格来自本项目原始STL，原点、三角面和尺寸保留；旋转和平移在对象层完成。可选倒角修改器默认关闭、没有应用到网格，避免在孔槽之间产生显示接缝。编辑网格属于真实改形；原来的尺寸验证不能自动覆盖手工修改后的模型。

后续打印当前设计时，继续使用[原始STL与装配说明](../cad/README.md)。若自行从Blender重新导出，需确认只选中四个打印件，并核对毫米尺寸及修改器设置。不要导出相机地面、五金或橙色占位块。

![零件平铺](parts-render.png)

## 验证与重建

[blender-validation.json](blender-validation.json)是重新打开已保存`.blend`后的检查结果：原始网格、米/毫米换算、装配包络、分解动画、高度调节端点和平铺方向。[geometry-review.md](geometry-review.md)记录原SCAD到Blender的坐标变换。

`.blend`内也嵌入了`START_HERE_先读说明.txt`。需要重建时，在包含同级`cad`目录的完整项目中运行：

```sh
"/Applications/Blender.app/Contents/MacOS/Blender" --background --factory-startup --python build_blender.py -- --render
"/Applications/Blender.app/Contents/MacOS/Blender" --background --python verify_blender.py
```

以上命令在本`blender`目录运行。生成脚本会重写本目录的模型和三张预览，手工编辑过的模型先另存。验证脚本只修改内存里的帧和参数，不保存或改写模型文件。

这是放在桌面上的试验夹具，质量不计入蝴蝶飞行重量。还没有实际打印、五金适配、带翼负载或自由飞行测试；当前也未建模蝴蝶整机、飞行外壳或尚未定型的翼根。
