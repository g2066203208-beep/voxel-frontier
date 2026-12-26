# 老师聊天｜原始资料固定查找入口

归档日期：2026-12-26。仅为接收与保存日期，不据此认定会议日期。

## 本次已保存的原始资料

用户在当前对话重新上传《AI总结.docx》，并粘贴老师后续补充原话。此前“本次未取回原件”的状态已由本次真实上传、读取与云端归档更新，不应继续依据旧摘要声称原件缺失。

原Word完整读取272个正文段落、无表格，含87个带时间戳的发言块。说话人1、2合计71个发言块，已另存原文检索副本，不擅自配对姓名。原Word开头的AI摘要与正文发言分别识别。原件和提取副本均保留疑似语音识别错字；本次没有音频听校。

本仓库公开，因此仅保存查找索引和校验信息，不公开私人会议逐字稿或补充原话。Drive原件和完整归档包回读权限均为shared=false，仅owner权限；未设置公开分享，未发送老师讨论群。

## 固定入口

归档目录：CAE工作室 / 老师聊天_原始记录_20261226归档

- 目录：https://drive.google.com/drive/folders/1ouV44gx-IeJt3rncqgEKvur7CCPLkJPX
- 原始Word：https://docs.google.com/document/d/1nhwulM4XTP7JsZ_foO3B9KQ-ZALByOfm/edit?usp=drivesdk&ouid=103290340093056825022&rtpof=true&sd=true
- 后续补充原话：https://drive.google.com/file/d/1zbPCKsddujTovfBDRklYfXHvj6zL8O0U/view?usp=drivesdk
- 说话人1和2全部原文（保留时间戳）：https://drive.google.com/file/d/1qKYP0Z9y74UDImgNUp4kHpGzJRjI5BNW/view?usp=drivesdk
- 完整归档ZIP：https://drive.google.com/file/d/1_SKBK4kVU9mCd4tJn4TOchyA-WNCVM6G/view?usp=drivesdk

以上均为已完成上传返回的真实地址。原始Word仍为application/vnd.openxmlformats-officedocument.wordprocessingml.document，不是经过转换的原生Google Docs；读取请使用Drive fetch。没有相关Drive权限的执行端只能看到索引，不能声称已读原文。

## 校验记录

| 对象 | 字节数 | SHA-256 | 核验方式 |
|---|---:|---|---|
| 原始Word | 27127 | 3c888217c7f2712a597070d4657b88c649d5c37a2f50f675e64ab757c428f878 | 本地上传原件、包内副本及Drive元数据一致 |
| 完整归档ZIP | 77178 | 57f815799072e356607871d3302d95f9fde62ed7c5ce8416e0ae234b16bea4e9 | 本地与Drive元数据一致；ZIP完整性及包内逐文件哈希通过 |
| 后续补充原话UTF-8文本 | 1062 | 955187c84d82ea5724932c95f1d7db27c45ecbe92337b307f9abe6e8f54f432f | 本地留存哈希；已通过Drive fetch回读全文 |
| 说话人1和2原文摘录 | 33629 | 447951af9def2f9d5b3fae3849f295d9a83562a76e79df6e154968aa05cccb83 | 本地留存哈希；Drive上传返回成功 |

完整ZIP含原始Word、后续补充原话、本次用户消息、Word全文提取、272段索引JSON、说话人1和2原文摘录、读取说明及manifest.json。用户要求保存的末句另置于完整消息，不混入老师引文。

## 后续读取规则

1. 用户提到“老师原话”“老师聊天”“AI总结”“12月两位老师会议记录”时，先从此入口读取原始Word或完整提取，再读取后续补充。原件仍可访问时，不应再次要求用户补发。
2. 原文、助手归纳、学生回复、研究方案、计算结果分开。不得给旧意见清单加引号冒充原话；不得把拟定工况数量、材料牌号、完成日期或协作分工写成老师指定。
3. 引用会议原文保留说话人编号及时间戳，并以包内P001—P272定位。转录不清处照录或另列疑点，不静默改字。未提供的日期、姓名和录音信息不补造。
4. 老师关于模态频率精度的原文应重新核读，不能由助手的“四位小数”方案倒推老师指定了该位数。
5. 疲劳相关前后两处表述均保留。会议原文中的汇报时间与后续补充分别记录，不用助手计划替换老师的日期表述。
6. 本次仅完成原始资料归档和查找登记，不改论文正文、模型、计算队列，不替用户发群或确认会议。
7. 本项目未启用跨对话记忆；依靠此持久资料入口实际检索，不承诺自动永久记忆。主分支的旧纪要是归纳材料，不能取代本次原件。

交流入口仍为Issue #52。此索引应随该Issue回执被后续工作首先读取。
