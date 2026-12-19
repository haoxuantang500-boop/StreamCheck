# 实测记录与可复现结论

这里的计数都来自仓库内可回放的记录。每次运行使用一个新解析器，不复用前一次运行的内部状态。实验只验证指定输入、分块方式和版本，不能估算生产故障率。

## 1. SGLang 漏掉第二个并行调用

[上游反馈 #57813](https://github.com/sgl-project/sglang/issues/57813) 描述了 Mistral 数组解析的丢失问题。实验固定 [MistralDetector 源码](https://github.com/sgl-project/sglang/blob/937059aa24/python/sglang/srt/function_call/mistral_detector.py) 和 [基类实现](https://github.com/sgl-project/sglang/blob/937059aa24/python/sglang/srt/function_call/base_format_detector.py)。完整路径调用 `detect_and_parse`，流式路径逐块调用 `parse_streaming_segments`。未在输入末尾人为增加额外的回调。

[北京与上海案例](../streamcheck/examples/sglang-weather.case.json) 共 129 字节，121 个 Unicode 码点。每次传入 5 个码点，最后一块只有数组结束符。

| 分块 | 从原始输入可观察到的事实 | 解析器输出 |
| --- | --- | --- |
| 8 | 首个工具名已出现 | `get_weather` |
| 14 | 北京调用闭合 | `{"city": "北京"}` |
| 24 | 上海调用闭合 | 未出现第二条调用增量 |
| 25 | 输入结束 | 流式结果共 1 条，完整结果共 2 条 |

这条证据把差异限制在隔离的解析路径中。它没有定位到某一条服务端语句。另一个 [天气与计算器案例](../streamcheck/examples/sglang-mixed.case.json) 在只传入一次完整字符串的流式回调中同样丢失第二个工具。

## 2. vLLM xLAM 分块边界实验

[上游反馈 #73621](https://github.com/vllm-project/vllm/issues/73621) 给出了多 token 分块的截断现象。这里对 [v0.34.0 的解析器源码](https://github.com/vllm-project/vllm/blob/v0.34.0/vllm/tool_parsers/xlam_tool_parser.py) 传入文本分块，未运行 tokenizer 和 OpenAI Serving 层。本文的字符宽度不能直接对应上游的 token 数。

固定输入完全是 ASCII。空格也是输入的一部分。

```json
[{"name": "get_weather", "arguments": {"city": "Paris"}}]
```

输入 SHA-256 为 `cbe771ad7119bcfbc70a03a9cd964bc0465c6b0bffd1a776a8351be15d133f88`。每次采集保存非流式调用、流式增量序列、版本与切点指纹。参见 [114 份原始实测记录](../streamcheck/examples/xlam-experiment.json)。

![57 种固定字符宽度的实测结果](experiment.png)

| 试验组 | 运行次数 | 完整通过 | 参数 JSON 无效 | 没有参数输出 |
| --- | ---: | ---: | ---: | ---: |
| 固定宽度 1 至 57 个字符 | 57 | 9 | 47 | 1 |
| 仅在字节 1 至 56 后切一次 | 56 | 0 | 34 | 22 |
| 单次回调整段输入 | 1 | 0 | 0 | 1 |

固定宽度能通过的取值是 **1、2、4、5、7、8、11、14、28**。例如 3 会失败，4 会通过。结果随切点位置改变，不存在简单的“超过某个字符宽度必然失败”规则。宽度 57 与整段对照是两次独立运行，分区相同。

单切点为 1 至 22 字节时，解析器仅产生名称。切点为 23 至 56 字节时，还产生一个左花括号。该现象与上游源码中分步返回工具名、左花括号和剩余参数的路径相符。

### 最小分块复现

可直接打开[缩减后的记录](repro/stream_d8b8ecc14eb9.case.json)或运行 `python3 -m unittest discover -s docs/repro`。

起始策略为 `chars:16`，内部切点为 16、32、48。保持 57 字节原样不动，缩减器经过 3 次试验得到唯一保留的切点 48。

| 字节区间 | 输入片段 | 该次回调看到的增量 |
| --- | --- | --- |
| `[0,48)` | `[{"name": "get_weather", "arguments": {"city": "` | `get_weather` |
| `[48,57)` | `Paris"}}]` | `{` |

只传一次会得到另一种诊断 `MISSING_ARGUMENTS`。因此对这个输入和 `INVALID_ARGUMENTS` 诊断而言，两块是能保留该诊断的最少分块数。通用缩减算法使用预算限制，不能保证所有输入都达到全局最小。

## 3. Semantic Kernel 的版本对照

依据 [Semantic Kernel #14614](https://github.com/microsoft/semantic-kernel/issues/14614) 所述的无索引调用场景，构造 387 字节的 Ollama NDJSON。两条完整调用分别包含 `city` 和 `zone`。在两个 Python 3.12 隔离环境中安装对应发行包，固定 Ollama Python 客户端为 0.6.5。仅替换客户端的 `chat` 返回值。非流式基准将同一批工具条目放到一个完整消息中，流式路径逐条返回，最后按库的消息加法归并。

| 实测发行版 | 完整结果 | 流式聚合结果 |
| --- | --- | --- |
| [1.45.0](../streamcheck/examples/kernel-145.case.json) | 2 条 | 仅剩 `get_weather`，同时携带 `city` 和 `zone` |
| [1.46.0](../streamcheck/examples/kernel-146.case.json) | 2 条 | `get_weather` 和 `get_time` 各自保留自己的参数 |

运行 `python3 -m streamcheck diff kernel-145 kernel-146` 会得到 `RESOLVED`。这两次检测采用相同的 18 字节分块和相同的 JSON 事件。分块用于复原 NDJSON 事件，SDK 接收的是完整事件对象。聚合输出只在最终相加后可观察到，因此标在流结束位置。源码可对照 [1.45.0 的连接器](https://github.com/microsoft/semantic-kernel/blob/python-1.45.0/python/semantic_kernel/connectors/ai/ollama/services/ollama_chat_completion.py) 与 [1.46.0 的连接器](https://github.com/microsoft/semantic-kernel/blob/python-1.46.0/python/semantic_kernel/connectors/ai/ollama/services/ollama_chat_completion.py)。

## 4. 合成样例与复验

[参数类型漂移](../streamcheck/examples/chat-drift.case.json) 受 [SGLang #35564](https://github.com/sgl-project/sglang/issues/35564) 启发，用合成增量验证整数、字符串和布尔值的差异。它没有运行该 Issue 提到的八个解析器。案例库中的 `simulation` 项会主动注入故障，便于修改切点时观察错误行为。

运行 `python3 -m streamcheck corpus --quiet` 可验证 15 个主案例。使用 `python -m pytest tests/test_compare.py` 可逐项验证扩展实验。若要重新执行上游代码并对照全部记录，请参考 [解析器实验环境](../integrations/README.md)。
