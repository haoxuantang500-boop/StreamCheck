# 可选的真实解析器实验

从仓库根目录运行以下命令。本项目内置案例已经包含结果，通常只需 `python3 -m streamcheck ui --open`。若要重复采集上游结果，才需要安装这些依赖并获取指定的源码。示例使用 uv 和 Python 3.12，也可以用等效的虚拟环境。

## 1. 隔离运行 SGLang 与 vLLM 解析器

```bash
uv venv --python 3.12 .venv-lab
uv pip install --python .venv-lab/bin/python -r integrations/requirements.txt
.venv-lab/bin/python integrations/pinned.py fetch
python3 -m integrations.verify_recordings --pinned .venv-lab/bin/python
```

`fetch` 只会下载 [固定提交的 SGLang 解析模块](https://github.com/sgl-project/sglang/tree/937059aa24/python/sglang/srt/function_call) 和 [vLLM v0.34.0 的 xLAM 解析文件](https://github.com/vllm-project/vllm/blob/v0.34.0/vllm/tool_parsers/xlam_tool_parser.py)。文件保存在 `integrations/.sources`，下载和执行前都会检查预先固定的 SHA-256。可设置环境变量 `STREAMCHECK_LAB` 选择其他存放位置。源码归各上游项目所有，按各项目原许可使用。

- SGLang 使用原始 `core_types.py`、`utils.py`、`base_format_detector.py` 和 `mistral_detector.py`。工具声明和环境开关使用轻量对象。解析器按非流式与流式分别实例化，前者调用 `detect_and_parse`，后者逐块调用 `parse_streaming_segments`。
- vLLM 使用原始 `xlam_tool_parser.py`。请求、基类初始化和输出 DTO 使用轻量容器，保留其实际文本解析与状态转移方法。token ID 参数传空列表，工具调用的随机 ID 不参与记录。
- 两条路径没有加载模型、GPU 驱动、tokenizer、调度器或网络服务。若要测试完整服务器，请从实际环境导出同一响应的 SSE 与独立基准再检查。不要据此推断其他模型或版本的表现。

使用真实实现自动缩减失败案例。下方第一条检查应退出 1，随后可离线复验。

```bash
python3 -m streamcheck check --example vllm-truncated \
  --adapter integrations/pinned.py --adapter-python .venv-lab/bin/python \
  --minimize --repro artifacts/xlam
python3 -m streamcheck replay artifacts/xlam/*.case.json
python3 -m unittest discover -s artifacts/xlam
```

重做 114 次分块实验。每次用新进程加载解析器，保留实际输出和边界指纹。

```bash
python3 -m integrations.sweep --pinned .venv-lab/bin/python --output artifacts/xlam-experiment.json
cmp artifacts/xlam-experiment.json streamcheck/examples/xlam-experiment.json
```

## 2. 实装 Semantic Kernel 的两个发行版

使用两个独立虚拟环境可保持依赖隔离。下面的显式 Azure 预发行依赖用于满足这两个版本的包元数据，测试中不会调用 Azure。完整 SDK 的下载量明显大于前一实验。

```bash
for v in 1.45.0 1.46.0; do
  uv venv --python 3.12 ".venv-sk-$v"
  uv pip install --python ".venv-sk-$v/bin/python" \
    "semantic-kernel[ollama]==$v" "ollama==0.6.5" "azure-ai-agents==1.2.0b6"
done

python3 -m integrations.verify_recordings \
  --kernel-145 .venv-sk-1.45.0/bin/python \
  --kernel-146 .venv-sk-1.46.0/bin/python
```

[semantic.py](semantic.py) 把已知的 Ollama 消息提供给真实的非流式和流式接口，再使用 SDK 的消息加法运算生成聚合结果。只模拟 `ollama.AsyncClient.chat` 的返回值。无需安装 Ollama 服务或下载模型。适配器使用测试版本的内部方法，新版本若变动需要同步调整。

## 3. 接入自己的框架

`--adapter` 指向本机可信 Python 脚本，`--adapter-python` 指定虚拟环境解释器。每个分块策略启动一个独立进程。没有 shell 展开，脚本从 stdin 读取一份 JSON，向 stdout 写回一份 JSON，日志写 stderr。默认超时 20 秒，使用 `--timeout` 修改。非零退出码、超时、非法输出按运行错误处理。子进程有普通本机脚本权限，请审查代码。浏览器和案例文件均不能指定适配器命令。

请求数据包含以下字段。

| 字段 | 内容 |
| --- | --- |
| `protocol` | 整数 1 |
| `format` | 识别后的格式名 |
| `text` | 完整 UTF-8 文本 |
| `chunks` | 按指定字节切点增量解码的字符串数组。一个多字节字符未收齐时该项可能为空 |
| `ends` | 每块结束的累计字节偏移，含最后一项 EOF |
| `tools` | 从显式基准或内置完整解析提取的函数名列表。自定义语法可传入 `--expect` 供工具注册使用 |

最小的响应形状如下。示例表示第一个分块产生名称，第二个分块产生参数。真实适配器应分别运行框架的完整解析和流式解析。

```json
{
  "engine": "example-parser",
  "version": "1.0",
  "batch": [{"name": "echo", "arguments": {"text": "ok"}}],
  "deltas": [
    {"chunk": 1, "index": 0, "name": "echo"},
    {"chunk": 2, "index": 0, "arguments": "{\"text\":\"ok\"}"}
  ]
}
```

- `chunk` 必须是非递减的 1 基分块编号。多个增量可对应同一块。只在结束时可见的聚合结果可标注为最后一块，并在案例说明中注明。
- `index` 是 0 基调用位置，`choice` 默认为 0，`id` 可选。参数可为 JSON 文本片段或完整对象。增量会按原顺序拼接。
- StreamCheck 写入输入与分块指纹。保存后可在无框架依赖的环境用 `replay` 验证。若要改动切点，需重新执行相应适配器。
- 传入 `--expect` 时以显式基准评判流式输出。若想检验框架自身两条路径的一致性，请省略它。另一次独立运行可检验人工确认的正确结果。

```bash
python3 -m streamcheck check output.txt --format json \
  --adapter ./my_parser.py --adapter-python .venv-parser/bin/python \
  -s chars:4 --record artifacts/current.case.json
python3 -m streamcheck diff artifacts/before.case.json artifacts/current.case.json
```
