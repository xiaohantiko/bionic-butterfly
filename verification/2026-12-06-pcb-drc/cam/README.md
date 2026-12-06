# 六层裸板 CAM 独立核验

赵栩晗 · 2026-12-06

[制造文件与参数](../../../hardware/mb05/a06-r2/FABRICATION.md) · [规则对比 PDF](../drc-comparison.pdf)

## 源板、光绘与钻孔

程序将发布的 KiCad 工程 ZIP 和裸板 CAM ZIP 作为输入。先比较 KiCad 中每个焊盘、各层过孔铜盘与 Gerber X2 的坐标、尺寸（过孔）和网络；再按 Excellon 刀具和坐标比对通孔及铣槽。轮廓中心线为 70.00 × 56.00 mm。462 个顶层端子均有对应的焊盘闪绘和阻焊开口；J11 两块地铜面各有两个复用触点标号。每一层的 237 个过孔铜盘均匹配。钻孔与源坐标的最大取整误差为 0.000708 mm 以内。另存的钢网审查记录给出了按圆角面积计算的 U2 锡膏开口覆盖率。[逐文件 SHA-256、层序和孔位](source-to-cam.json) · [U2 焊盘与钢网审查](u2-paste-review.json)

## 铜图通断

复查将六张光绘各自展开成 7000 × 5600 像素图，每像素 10 µm。按实际铜图建立四邻接连通区，使用 237 个贯穿过孔和 4 个金属化槽在各层之间建立连接，逐一比较物理导通组和源板的预期网络。86 个命名网络均连续，22 个有意悬空的端子分别独立，462 个焊盘端子中检出开路 0 处、异网短接 0 组。此项重建仅用焊盘或钻孔的物理坐标采样，铜图自带的网络标签不参与通断判断。有限栅格与成品电测是两个不同阶段，样板接收时仍要核对板厂电测和实物。[连通域与各层数据](gerber-netcheck.json)

还在临时副本做了一次故障注入。将 U2.1（SPI_MISO）和 U2.2（GND）用 0.08 mm 铜线相连，再在 R49.1 焊盘中心留下内径 0.08 mm、外径 0.18 mm 的断铜环。程序以退出码 1 报出 GND 与 SPI_MISO 短接、ACT_V 分成两组，和人为插入的两处故障吻合。上述故障只出现在临时测试副本。

从仓库根目录复现。第一项仅需 Python 和仓库内的 PCB 读入模块。第二项另需 Gerbonara 1.6.3、NumPy 2.5.5、Pillow 13.0.0、SciPy 1.18.1 和命令行工具 rsvg-convert 2.62.2。后两条指令将 JSON 写入临时目录。

```sh
board=hardware/mb05/a06-r2/Butterfly-MB05-PCB-Bench-A06-R2-KiCad.zip
cam=hardware/mb05/a06-r2/Butterfly-MB05-A06-R2-Bare-PCB-CAM.zip
checks=verification/2026-12-06-pcb-drc/cam
python3 "$checks/audit_cam.py" . "$board" "$cam" /tmp/mb05-source-to-cam.json
python3 "$checks/raster_netcheck.py" . "$board" "$cam" /tmp/mb05-gerber-netcheck.json
```
