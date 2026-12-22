# Seedance 省钱 Skill

[English](README.md)

让 Claude Code、Codex 等 AI 编程助手帮你生成 Seedance 视频，**而且不会超预算**。每次生成前先估价，到了上限就停，最后告诉你每条能用的片子实际花了多少钱。

只有一个 Python 文件，不用装依赖。

> **利益说明：** 作者与 [PxRouter](https://pricing.pxrouter.com/zh/?utm_source=github&utm_medium=readme_zh&utm_campaign=budget_skill) 合作，本工具调用的是它的付费接口。代码和文档由 AI 协助完成。

## 先用 480p 试，真的更省吗？

不一定。按 `seedance-2.5-yh` 的价格，4 个 5 秒镜头：

| 每个镜头试几次 | 480p 试，720p 出片 | 全部用 720p | 哪个便宜 |
| --- | --- | --- | --- |
| 2 | $2.16 | $1.74 | 全部 720p |
| 3 | $2.80 | $2.61 | 全部 720p |
| 4 | $3.45 | $3.48 | 先试再出 |
| 5 | $4.09 | $4.35 | 先试再出 |

因为最后还要多生成一次 720p，所以试到第 4 次才开始划算。不用 key 就能算你自己的情况：

```bash
python3 seedance-budget/scripts/seedance.py plan --shots 4 --takes 5 --seconds 5
```

## 安装

```bash
git clone https://github.com/Aboo815/seedance-budget-skill
mkdir -p ~/.claude/skills
cp -r seedance-budget-skill/seedance-budget ~/.claude/skills/
```

Codex 用户把同一个文件夹复制到 `~/.codex/skills/`。

然后[注册并创建 key](https://cn.pxrouter.com/register?utm_source=github&utm_medium=readme_zh&utm_campaign=budget_skill)，分组选 **Value line**，再在终端里设置：

```bash
export PXROUTER_API_KEY="你的 key"
```

最低充值 3 美元。接着直接对 AI 助手说：

> 帮我做 4 条 5 秒的竖版陶瓷杯产品视频，总价控制在 3 美元以内，开始前先告诉我价格。

## 它会做什么

- **先估价。** 单次超过 `--max-usd`，或总额超过 `--budget`，就不会提交。
- **不会自动重复提交。** 网络断开时会提醒你先查使用日志，因为任务可能已经扣费。
- **可以续上。** 等待超时后继续查原来的任务，不用重新付费。
- **算出每条可用片子的真实成本。** 废片也算进去。
- **保护 key。** 只从环境变量读取，不打印，下载跳转到其他网站时也不会带过去。

## 使用前请知道

- 费用是按 [PxRouter 价目表](https://pxrouter.com/docs/yh/)估算的，核对日期为 2026-12-22，实际以使用日志为准。
- 低价线和 PxRouter 的官方 Seedance 线是不同渠道。大批量使用前，请先用自己的提示词测试画质和速度。
- **当前版本 0.1。** 测试用的是模拟接口，还没有做过完整的付费实测。请先生成一条短片试试，有问题欢迎[反馈](https://github.com/Aboo815/seedance-budget-skill/issues)。

## 运行测试

```bash
python3 -m unittest discover -s tests
```

MIT 许可。Seedance 是字节跳动的模型，本项目与字节跳动没有关联。
