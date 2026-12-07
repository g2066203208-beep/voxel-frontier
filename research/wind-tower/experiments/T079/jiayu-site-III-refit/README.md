# III 类研究支路：原 V7 七波双水平重新调幅

使用 GB 18306—2015 对 III 类研究支路调整后的 PGA=0.0625g、Tg=0.45 s，与原研究谱保持 TD=6.56 s；此为场地敏感性对照，不主张实际机位为 III 类。

复用相同七对真实分量；通过线性规划最小化全离散周期范围 0.1–10 s 的最大绝对相对偏差。每组两水平分量同倍率、不更改时间轴。工程标准没有在这里规定 1.65 m/s² 上限：它只是本敏感性试算的诊断限制，用于让各记录 PGA 保持接近旧 V7 包络。倍率约束也不是规范要求。完整谱最大偏差 41.83%→13.10%；重点周期窗 41.24%→13.10%。分别复核了新时程长度、时间轴、两个分量的共同调幅和实际 PGA。没有做 III 类结构时程计算或工程验收。

`python refit.py <解压后的 T079_SEVEN_RESEARCH_WAVES.zip 目录> out`（需要 NumPy、SciPy）会生成七组经过核验的双水平时程、转换表、谱对比和收据。源包不改，II 类仍使用原 V7；III 类不能替换已经算过的 II 类结构结论。[源包和版本](https://github.com/g2066203208-beep/voxel-frontier/blob/e19a6d764d9f2ca01147ed0cd88e275d43643571/public/thesis-studio/seismic-archive/v7/T079_SEVEN_RESEARCH_WAVES.zip)。
