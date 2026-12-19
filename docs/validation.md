# StreamCheck 0.1.0 本地验收

验收日期为 2026 年 12 月 20 日，环境为 macOS arm64。下列结果来自本机运行。GitHub Actions 工作流已通过 actionlint 1.7.12 检查。各次提交在 Ubuntu 上的运行结果和报告见 [GitHub Actions 记录](https://github.com/haoxuantang500-boop/StreamCheck/actions/workflows/tests.yml)。

## 从源码复验

在项目根目录使用 Python 3.10 或更高版本执行。以下命令不需要安装依赖。

```bash
python3 -m streamcheck corpus --quiet
python3 -m streamcheck diff kernel-145 kernel-146
python3 -m streamcheck replay docs/repro/*.case.json
python3 -m unittest discover -s docs/repro
python3 -m streamcheck check --example chat-parallel --example claude-unicode \
  --example hermes-tags --example ollama-indexless --matrix --require-baseline --quiet
```

| 检查 | 本地结果 |
| --- | --- |
| 主案例 | 15/15 诊断符合预期，6 个无异常，9 个稳定复现预设或实测故障 |
| SDK 版本对照 | `RESOLVED`，相同输入下从 1 条恢复为 2 条调用 |
| 缩减后的复现文件 | 重放签名符合预期，自动生成的单元测试通过 |
| 4 个正常输入 × 6 种传输策略 | 24/24 通过，均提供独立比较依据 |

## 开发与实验验证

- Python 3.10.20、3.11.15、3.12.13、3.13.13、3.14.6 分别运行同一套 pytest 测试，每个环境 169 项通过。Python 核心包行覆盖率 93.89%，统计范围不含前端和可选的外部适配器。
- Chrome 无头浏览器覆盖导入、播放、切点缩减、版本对照、数值类型、报告导出和本地文件重开。在 360 至 1440 像素的六种视口下检查页面宽度。单文件报告回放期间未发出 HTTP 请求。
- 用隔离解析器或实装 SDK 重新采集 6 个主案例，增量和诊断均与保存的记录一致。vLLM xLAM 的 114 次分块实验重新生成的 JSON 文件与内置文件逐字节相同。
- 采集过程使用已保存的文本或构造的事件，未启动模型推理服务，也未验证 GPU、模型分词或线上网络条件。

安装开发依赖、运行完整测试与浏览器测试请参阅 [README](../README.md)。复验上游解析器请参阅 [实验环境](../integrations/README.md) 和 [实测记录](experiments.md)。
