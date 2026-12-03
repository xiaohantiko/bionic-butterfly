# Slim 独立工程生成

来源为已经从嘉立创 EDA 专业版 3.2.186 导出的 `butterfly-v1/eda/Butterfly-V1-flight-layout-draft.epro2`。本次只读取它；所有改动写入新的 `Butterfly_V1_Slim` 工程包。生成器不访问 GUI、数据库或私有 API。

依据公开的[专业版原生格式 V3](https://prodocs.lceda.cn/cn/format/index/)及实际成功导入过的原生副本。压缩包根目录保留 `project2.json`、一个 `.epru`、`IMAGE/`。`project2.json` 只有项目标题等元数据，没有可以单独替换的项目 UUID。

生成器将 89 个本地文档的 UUID 全部更新，包括 BOARD、SCH、3 个 SCH_PAGE、PCB、PANEL、82 份器件/符号/封装库；保留系统文档 ID `CONFIG` 和 `BLOB`。所有对本地文档的精确引用同步更新，包括 SCH/PCB 的 `META.board`、SCH_PAGE 的 `META.schematic`、器件的 Symbol/Device/Footprint，以及默认图框。文档内部 primitive ID 和元件 `Unique ID` 保持原样，从而保留原理图与 PCB 的对应关系。真实 `PAD_NET` 记录 183 条及网络名完全保留。

`.epru` 按每条 `envelope || payload |` 完整重写，删除记录保留空 payload，即 `|||`。源文件末尾 BLOB 缺少结束符，生成器修复该结束符并保持 BLOB 在末尾；不使用追加文本方式合库。原有原理图图片随文档 UUID 重命名，旧 PCB 图片省略，让 GUI 重新生成。

板框原生单位为 mil，10×28 mm 对应 393.7007874×1102.3622047 mil。52 个元件由 `engineering/slim-layout-plan.json` 的完整 `placements` 字典决定：每项为 `{ref,id,xMm,yMm,rotation,layer}`，`layer` 为 1 或 2。这里只替换位置、角度、所在面，并把原有中心位号标签同步搬移；不改焊盘或网络。4 层、0.4 mm 物理层叠保持不变。

根据最终 ENET 同位号的 Value，只补 PCB `COMPONENT.attrs` 中**已经存在且为空**的 `Value`，非空值及缺失字段保持原样；报告列出补齐位号。原理图 C1=100nF、C11=1uF、C13=100nF 与全部字体小于原生字号 100 都有断言。

执行方式（在工作区根目录）：

```sh
python3 output/butterfly-v1-slim/tools/clone_slim_native.py \
  --source output/butterfly-v1/eda/Butterfly-V1-flight-layout-draft.epro2 \
  --layout output/butterfly-v1-slim/engineering/slim-layout-plan.json \
  --enet output/butterfly-v1/eda/Butterfly-V1-final.enet \
  --output output/butterfly-v1-slim/eda/Butterfly-V1-Slim-layout-draft.epro2
```

生成器拒绝覆盖任何现有包或报告。输出旁的 `.report.json` 记录旧新 UUID、输入输出 SHA256、3 个页面 UUID、PCB UUID、52/183 数量及全部允许修改之外的逐条语义一致性检查。

导入时使用“导入嘉立创 EDA 专业版工程”，选择**新建本地工程** `Butterfly_V1_Slim`，不要合并到原 V1 工程。新文档 UUID 可以防止与 V1 文档发生覆盖，选择新工程才能同时保持项目列表分离。关闭自动关联封装/模型，保留包内已经验证的库映射。导入后重新导出 ENET 与 PCB pads 清单，验证 52 元件/183 pin-net、封装方向和10×28 mm板框；导入结果才是最终验收。包仍是未布线设计草稿，不含 Gerber。
