# StreamCheck

**离线回放大模型的工具调用，找出丢失的调用、拼错的参数和触发故障的分块边界。**

StreamCheck 可以读取原始模型文本、SSE 和 NDJSON。它把每条工具调用按选择分支与调用索引归并，与完整输入或独立基准对比，并把失败保存为可复验的案例。日常使用只需要 Python 3.10 或更高版本，无需 GPU、模型权重、密钥或网络。

![并行天气查询的分块时间线、调用对比和缺失诊断](docs/overview.png)

## 一分钟跑起来

在 macOS 上双击项目里的 **启动 StreamCheck.command**。也可以在项目根目录运行以下命令。

```bash
python3 -m streamcheck ui --open
```

服务自动选择空闲端口，只监听本机。按 `Ctrl+C` 关闭。浏览器不会将输入写入案例库文件，刷新页面前请导出想保留的记录。若手边只有单文件 HTML 报告，双击即可回放其中的证据。

1. 打开 **并行天气查询**，检查非流式结果中的北京和上海。流式一侧只有北京。点击“查看原调用”可以高亮缺失的上海对象。
2. 用空格播放或暂停，用左右方向键逐块移动。第 24 块时，输入中的第二个对象已经闭合。第 25 块是流结束的位置，此时才足以确认调用缺失。
3. 打开 **工具参数截断 → 分块实测**。点击 16 和 1，观察相同的 57 字节输入如何产生损坏和完整的 JSON。切到“单个字节切点”可以查看最小分块复现。
4. 打开 **调用误合并 · 1.45 → 查看对照**。两次运行的输入、切点和基准相同，可以检查不同版本的实际输出。
5. 使用 **导入数据** 粘贴或拖入自己的记录。如果有单独保存的非流式响应，可同时提供。点击“导出”保存案例、诊断 JSON 或独立 HTML。

## 检查自己的记录

命令行接受原始文件、标准输入 `-`、`*.case.json` 和案例目录。目录只递归读取 `*.case.json`。安装到虚拟环境后可以用 `streamcheck` 替代 `python3 -m streamcheck`。

```bash
python3 -m streamcheck examples
python3 -m streamcheck check --example chat-parallel --matrix
python3 -m streamcheck check --example sglang-weather --repro artifacts/repros
python3 -m streamcheck replay artifacts/repros/*.case.json
python3 -m unittest discover -s artifacts/repros
```

上面的第三行应返回退出码 1，因为保存的实测记录确实丢了一次调用。后两行验证已知诊断能稳定复现。

```bash
python3 -m streamcheck check response.sse --expect nonstream.json \
  --matrix --require-baseline --ignore-ids \
  --json artifacts/report.json --html artifacts/report.html \
  --junit artifacts/results.xml --repro artifacts/repros
```

若两个响应来自独立请求且调用 ID 由服务随机生成，可加 `--ignore-ids`。该选项只放宽跨请求比较，仍会检查同一流内的 ID 冲突。请确认两次推理本应生成相同的工具调用，随机采样差异也可能导致比对失败。

| 子命令 | 用途 | 成功判据 |
| --- | --- | --- |
| `ui --open` | 本地回放工作台 | 服务启动，浏览器可访问 |
| `examples --export DIR` | 列表或复制内置案例 | 复制完成且没有覆盖已有案例 |
| `check` | 检查新输入，支持多策略 | 全部运行无异常 |
| `replay` | 验证含复现元数据的文件 | 输入摘要和诊断签名可重现 |
| `corpus` | 回归测试内置案例库 | 每个案例的诊断代码与预期一致 |
| `diff A B` | 比较两份案例或两个内置 ID | 输入和基准可比，B 通过检查 |

检查类命令使用退出码 **0** 表示通过，**1** 表示检测失败或诊断变化，**2** 表示输入、配置或适配器错误。加 `--json -` 可只向标准输出写 JSON。

### 分块策略

| 选项 | 语义 |
| --- | --- |
| `-s full` | 所有输入作为一次流式回调，仍与非流式解析独立比较 |
| `-s char`、`-s chars:8` | 每次 1 个或 8 个 Unicode 码点 |
| `-s bytes:1` | 每次 1 字节，允许在 UTF-8 多字节字符中间断开 |
| `-s random:17:42` | 每块 1 至 17 字节，随机种子为 42 |
| `-s cuts:10,24` | 在已读 10 和 24 字节时分别切开 |
| `--matrix` | 整段、1/2/8 字符、单字节和带种子的随机分块 |
| `--sweep` | 整段和每一个单切点，限 1024 字节以内 |
| `--repro DIR --minimize` | 保持输入字节和诊断签名，尝试删除多余切点 |

`-s` 可以重复传入。实测记录绑定原始切点。使用 `--parser native` 可对原输入运行内置参考解析器。要重跑指定框架，请显式提供 [可信适配器](integrations/README.md)。字符分块与模型 token 分块含义不同。

## 已包含的实测证据

| 解析器 | 输入与条件 | 观测结果 |
| --- | --- | --- |
| [SGLang MistralDetector](https://github.com/sgl-project/sglang/issues/57813) · `937059aa24` | 北京、上海两个天气调用，每 5 字符一块 | 完整解析 2 次，流式输出 1 次 |
| [vLLM xLAMToolParser](https://github.com/vllm-project/vllm/issues/73621) · `v0.34.0` | 同一份 57 字节输入，每块 1 或 16 个字符 | 单字符通过，16 字符时参数仅剩 `{` |
| [Semantic Kernel Ollama](https://github.com/microsoft/semantic-kernel/issues/14614) · `1.45.0` 和 `1.46.0` | 巴黎天气和东京时区，共 22 块 | 1.45.0 聚合出 1 次调用，1.46.0 保留 2 次 |

前两项直接运行隔离后的上游解析源码。第三项使用两个正式发行的 Python 包，只替换 Ollama 网络返回值。未启动模型服务器。其余协议样例和故障模拟在界面里单独标明。详见 [实测方法与结果](docs/experiments.md)。

```bash
python3 -m streamcheck diff kernel-145 kernel-146 --html artifacts/versions.html
python3 -m streamcheck diff vllm-truncated vllm-character --allow-rechunk
python3 -m streamcheck corpus --html artifacts/streamcheck.html
```

## 证据边界

- 只有客户端流时，`wire-replay` 检查传输分块是否影响归并结果。上游完全漏发且没有可见痕迹的调用，需要 `--expect`、原始输出或最终快照才能识别。严格 CI 可启用 `--require-baseline`。
- 完成事件中的参数单独交叉验证，损坏的增量不会被正确的最终快照覆盖。调用缺失的诊断位置表示可以确认缺失的时刻，无法仅凭客户端流确定服务端代码行。
- 输入和导出文件可能包含敏感参数。分享前请脱敏。内置解析器不会执行模型请求的函数。外部适配器拥有当前用户的脚本执行权限，只运行自己信任的代码。
- 当前覆盖 [格式与接口说明](docs/format.md) 中列出的函数调用子集，暂不包含在线抓包、真实 token 化、模型推理和所有厂商的内置服务端工具。

## 开发与验证

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[dev]'
python -m pytest -q --cov=streamcheck --cov-fail-under=90
ruff check streamcheck tests integrations
ruff format --check streamcheck tests integrations
mypy streamcheck
```

浏览器测试单独安装 Playwright。已有 Google Chrome 时，可设置 `STREAMCHECK_BROWSER=chrome` 并省略下载 Chromium 的步骤。

```bash
python -m pip install playwright
python -m playwright install chromium
python -m tests.ui_smoke
```

[GitHub Actions](.github/workflows/tests.yml) 在 push、pull request 或手动触发时测试 Python 3.10–3.14，构建发行包，并执行浏览器检查。工作流上传内置案例的 JUnit、JSON 和离线报告。项目核心不依赖第三方运行库。

- [输入、案例格式、Python API 与诊断](docs/format.md)
- [实测方法与分块敏感性实验](docs/experiments.md)
- [运行真实解析器与自定义适配器](integrations/README.md)
- [内部结构和测试策略](docs/architecture.md)
- [首版验收记录与复验命令](docs/validation.md)
