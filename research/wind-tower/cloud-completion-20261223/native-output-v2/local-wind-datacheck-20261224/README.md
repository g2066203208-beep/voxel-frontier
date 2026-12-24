# 本机单风 Abaqus/Standard Data Check 队列
用户2026-12-24要求执行原生Data Check。queue98.csv由已验真实包的96个动力候选及两个静力母INP逐行生成，静力各含4个控制姿态，合计104个结构工况、98次输入检查。全部状态PENDING_LOCAL_CHECK，不能把云端文本验证计为原生检查。当前ChatGPT容器无Abaqus、本机D盘远程执行或许可接口，本机Codex执行。继续维持地震与风震组合HOLD。
## 顺序与操作
1. D盘新目录下载各唯一附件一次，使用已认证GitHub访问；核对永久包/附件哈希及每个生成deck哈希。静力用RUN_STATIC.ps1 -Model A100（再IR120），不传-Solve。动力包用原版prepare_output_v2.py materialize --package <解压目录> --case <case_id> --model <model> --dest <D盘新目录> --profile fine，核对queue98.csv中的deck_sha256。进入新目录执行RUN_CHECK.ps1（不传-Solve）。
2. 按tier顺序：2静力输入、32个高风控制动力输入、24个运行风动力输入、40个其余高风动力输入。串行检查，第一类失败则停止该类，定位实际.dat/.msg/console，不盲目重试或改物理模型。资源依本机许可/硬件确定，不覆盖旧ODB。检查命令本身为abaqus job=run_dc input=run.inp datacheck interactive；已有脚本使用D盘及可控CPU/内存。
3. 每案记录真实solver版本、命令、输入SHA、退出码、原生完成标志、error/warning计数及逐条警告处置，检查全塔S/E/U/A/RF、RNA历史、法兰及上下钢混输出请求是否受支持。仅退出码0不是验收。对不支持的变量如实报告，不静默删减。保存原生日志与receipt，并在Issue #52反馈状态。Data Check不是求解或实际输出完整性证明。原生ODB验证必须依后续正式求解。
4. 本轮只执行Data Check，不启动-Solve，不执行地震及风震组合，不重跑OpenFAST。高风输入为线性扰动候选，不代表实际破坏或规范认证。已有历史计算保留，仅在模型/输入/输出及验证口径完全一致时复用检查证据。
