# EUS 胃肠与上腹部 3D 解剖图谱

仓库提供可独立运行的标准解剖对照页，以及 BTCV 0001 病例图谱的网页模板和重建脚本。

## 浏览标准解剖

下载或克隆仓库后，用 Chrome 或 Edge 打开根目录的 `index.html`。在图中拖动可旋转，亦可按系统显隐或聚焦单个结构。页面包含 34 个参考网格，涵盖肝脏、食管下段、胃、十二指肠、胰胆、双肾和主要血管，包括腹主动脉与下腔静脉。

参考网格来自 BodyParts3D 4.0，© The Database Center for Life Science，依据 CC BY 4.0 分发。上游 human-atlas 简化并打包网格，本项目选取上腹部结构、转换为毫米、坐标保留 0.01 mm，并添加中文名称和配色。FMA 与 FJ 标识保留在 `reference.js`。图层组织参考 BodyVista。[上游署名](https://github.com/ashemag/human-atlas/blob/1c38bf35c254a891200d3cedecfd57abebe83d8d/public/ATTRIBUTION.md) · [BodyParts3D 许可](https://dbarchive.biosciencedbc.jp/en/bodyparts3d/lic.html) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) · [BodyVista](https://github.com/FreedomIntelligence/BodyVista)

[在线打开](https://shendulcf.github.io/eus-gi-anatomy-3d/)。在「虚拟扫查站点」切换胃体、经胃腹腔干和十二指肠站点。可围绕当前贴壁点水平转向 −180° 至 +180°，上下倾斜 −90° 至 +90°（正角度朝头侧），步长 1°。「扇面开角」默认 180°，可按 1° 步长在 60° 至 180° 间调节。「成像深度」默认 80 mm，可在 20–160 mm 间按 5 mm 调节。切换站点会保留开角和深度。「复位扇面」恢复 180°、80 mm 及当前站点的默认方向。扇面截面根据探头与可见参考网格的交线绘制。拖动三维模型或调整「观察视角」只改变观看方向。二维截面默认按矩形展开，横轴是相对扇面中心线的角度，纵轴是距探头的径向深度；同一组织在展开图中的形状会随投影改变。在「显示方式」切换到「扇形」可以对照其几何形状。窄屏上，截面与探头控件位于模型下方。

**移动探头。** 选择经胃或十二指肠站点，在三维图下点「在壁面上选点」，点按或拖动胃壁、十二指肠壁即可移动声束起点。选点时三维图单独显示对应壁面，二维截面继续使用已勾选的解剖图层。用「观察视角」旋转到另一侧后可继续选点。「完成定位」回到原图层；「复位位置」返回本站默认接触点。此处以器官表面网格近似探头接触面，展示静态解剖关系。

**[直接观察胆总管与胰管](https://shendulcf.github.io/eus-gi-anatomy-3d/?view=ducts&v=42)**，或在「观察结构」选择「胆总管与胰管」。该视图在十二指肠站点恢复默认扇面，只显示两条管道；绿色为胆总管，金色为胰管。源网格 FJ3079 连续经过胆囊管汇合区并延伸至胰管末端附近，本项目按该汇合区将其划为近端肝总管与远端胆总管。这是同一参考人体上的教学分段。

**用一个站点练习辨认血管。** 选择「经胃 · 腹腔干」，在「当前截面结构」点选「腹腔干」，观察截面上的描边和三维模型中的透视定位。也可以直接点截面上的轮廓反查名称。转动探头时，图例随扇面内可见的交线更新；关闭动脉图层后，对应名称和标记会消失。再次点同一名称可取消定位。这里显示的是教学网格的几何交线。

肝脏由同一参考人体的 8 个肝实质网格组合显示，可通过「显示系统 → 肝脏」整体显隐。食管下段取自原始食管网格 FJ2563，自下端沿头脚方向保留 70 mm。近端截口为显示边界。

肠系膜上静脉在十二指肠水平部前方跨过。图谱对该交叉处做了局部几何修正，网页与两份下载模型使用同一份修正网格。位移参数见[模型处理说明](ATTRIBUTION.md)。

## 网格相交复核

上一版在 33 个网格的 528 种两两组合中，本轮局部修正使有表面相交的组合从 76 对减少到 55 对。本版将胆道分段后，34 个网格的 561 种组合中有 57 对存在表面接触。接触包括同一解剖名称下的网格、血管或腔道连接区域，以及需要对照影像复核的界面。[逐对记录](tests/mesh_contacts.tsv)列出了网格编号和复核状态。分类描述几何接触的位置；临床解剖精度仍需独立评估。

发布前可以在仓库根目录运行以下检查，对比网页、Blender、GLB 的网格相交记录，并检查十二指肠水平部与肠系膜上血管的前后顺序。

```sh
blender -b --python-exit-code 1 -P tests/test_mesh_contacts.py
```

## 下载标准解剖模型

[下载 Blender 工程](https://github.com/shendulcf/eus-gi-anatomy-3d/raw/refs/heads/main/assets/EUS-BodyParts3D-reference.blend) · [下载 GLB](https://github.com/shendulcf/eus-gi-anatomy-3d/raw/refs/heads/main/assets/EUS-BodyParts3D-reference.glb) · [署名与许可](ATTRIBUTION.md)。两个模型都包含与网页对应的 34 个网格、材质及结构标识。使用 Blender 4.3 重新导出：

```sh
blender -b --factory-startup --python-exit-code 1 -P scripts/export_reference.py -- /tmp/eus-reference
```

## 本地生成病例图谱

病例模板用到 BTCV 0001 原始 CT、标签和对应 Blender 工程。请从 [BTCV 原项目](https://www.synapse.org/Synapse:syn3193805/wiki/217753) 按其访问条款取得原始影像和分割，并准备已取得的病例工程。输入校验值和站点坐标见 [几何清单](BTCV-0001/geometry.json)。病例影像及其模型、截图和 Slicer 复核包存放在原病例工作区。

进入 `BTCV-0001/`，将对应的 Blender 工程放在此目录，执行：

```sh
cp atlas.template.html atlas.html
python rebuild_mpr.py img0001.nii.gz label0001.nii.gz
blender -b BTCV-0001.blend --python-exit-code 1 -P export_assets.py
```

命令填充病例切面、网格和镜路，并生成 GLB。打开 `atlas.html` 时保留上一级目录中的 `reference.js`。启用 Slicer 场景导出需要填充复核场景插槽。使用 `rebuild_gi.py` 可从匹配的原始标签重建胃和扫描范围内的食管表面。更多见 [病例使用说明](BTCV-0001/使用说明.txt)。
