# 不会说话的模型

这份笔记的中文就是它自己；英文版是 `EMBEDDING.md`。

层调用的模型是会回答的：`litellm.completion`，带着代理的消息，带着会话的工具，
带着回答的流式输出。不会回答的模型——嵌入模型和重排模型——就在同一扇门后面，
而层把这扇门打开了。

这里写清楚层怎么调用它们，以及为什么是这个样子。

## 两个调用

```python
from models_access import LiteLLMBackend

backend = LiteLLMBackend("openai/text-embedding-3-small")
vectors = backend.embed(["the layer", "the agent"])
vectors.vectors      # 每段文本一个向量，顺序就是文本的顺序
vectors.cost         # 这次调用花了多少
vectors.tokens       # 这次调用用了多少 token

backend = LiteLLMBackend("cohere/rerank-v3.5")
ranking = backend.rerank("what is the layer?", ["a document", "another one"])
ranking.results      # 文档，最好的在最前面
ranking.cost
ranking.tokens
```

三个数据类，放在自己的模块里（`embeddings.py`）：

| 数据类 | 装的是什么 |
|---|---|
| `Embedding` | `vectors: list[list[float]]`、`cost: float`、`tokens: int` |
| `Reranking` | `results: list[Reranked]`、`cost: float`、`tokens: int` |
| `Reranked` | `index: int`、`score: float`、`document: str` |

向量是厂商的回答，顺序就是文本的顺序：调用者不该去猜哪个向量属于哪段文本。重排是
厂商的回答，最好的文档在最前面：厂商的顺序被保留下来，因为一个说得出哪篇文档最好的
重排模型，比一个只说每篇文档有多好的重排模型说得更多。

花费像聊天的花费一样记：数出回答的 token，查出模型的价格。没有价格的模型不
花钱——它的花费是不知道，不是零。

## 重试、密钥和地址都是层自己的

这些调用走的是聊天走的同一扇门：同样的重试，同样的重试也修不好的错误，同样的
密钥（设置里的那个，没有就用厂商环境变量里的那个），同样的地址（模型自己的，
没有就用厂商的），同样的 litellm 别名文件。

调用者设置的参数是调用自己的参数：嵌入是 `input`，重排是 `query` 和 `documents`。
它们和 `messages`、`tools` 一样是保留的：代理自己设置它们，用户在 `model_kwargs`
里写它们，只会在运行时才把调用弄坏。

## 一个模型是什么：聊天、嵌入还是重排

价格表说明一个模型做什么：每一条都有 `mode`。层读它：

```python
from models_access.prices import mode_of

mode_of("text-embedding-3-small")   # "embedding"
mode_of("rerank-v3.5")              # "rerank"
mode_of("gpt-4o")                   # "chat"
```

表里没有的模型是聊天的：层对一无所知的模型做的就是聊天。用户也可以说别的——注册表
条目里的 `mode` 告诉层，一个价格表不认识的模型做什么：

```yaml
# ~/.model-access/settings.yaml
models:
  embedder:
    model_name: openai/qwen3.7-text-embedding-flash
    api_base: https://dashscope.aliyuncs.com/compatible-mode/v1
    mode: embedding
```

用户的说法胜过价格表。不在注册表里的模型留着会话的模式；注册表里没有说模式的模型，
留着价格表说的那个。

## 试跑真的调用模型

试跑也读模式。不会说话的模型不会被问候：它被问的是它做什么，而且它真的被调用了——
嵌入模型被要向量，重排模型被要排序。

```
model: openai/text-embedding-3-small
provider: openai
the model does not answer: it embeds the texts
answer: 1 vectors, 1536 dimensions
latency: 212 ms
cost: 0.000020
```

工具不会问一个不说话的模型：嵌入里没有工具，报告也不会说工具没有检查。

## 层的家族认得不会说话的模型

内置的家族表是这些关系的底线。它加上那些肯定是对的家族：

| 家族 | 厂商 |
|---|---|
| `text-embedding-` | openai |
| `embed-` | cohere |
| `rerank-v` | cohere |
| `rerank-english` | cohere |
| `rerank-multilingual` | cohere |

cohere 的重排家族是三个而不是一个：voyage 有 `rerank-2` 和 `rerank-2-lite`，
而一个 `rerank-` 的家族会把它们送到 cohere 去。不确定的关系不进底线：它属于
用户自己的文件，在那里它可以被改。

层不认识的厂商（`voyage`、`jina`、`bge`）的家族，说的是一个层不去找密钥的厂商：
这样的模型的密钥得自己给（注册表条目里的 `api_key`，或者 `model_kwargs`）。

## 网关记下花费

`ModelGateway` 在后端前面，记着它花了什么。它认得这两个调用，也记下它们的花费：

```python
gateway = ModelGateway(LiteLLMBackend("openai/text-embedding-3-small"))
vectors = gateway.embed(["a text"])
gateway.total_cost       # 这次调用花了多少
gateway.total_tokens_in  # 这次调用的 token
```

## 不改的东西

- **注册表还是一个注册表。** 嵌入模型就是它的一个模型，有自己的地址和自己的密钥：
  没有新的东西要学。条目里的 `mode` 只是多一个字段。
- **页面写设置。** 它不调用嵌入，也不显示向量：一个向量是很多数字，而页面是设置
  的页面。页面在模型的表单里给出模式。
- **试跑是一次真的调用。** 它对会说话的模型说你好，对嵌入模型要它的向量。模型的
  状态是上次试跑的回答：给出了向量的嵌入模型是绿的。

## 模式属于模型，不属于页面

模式是一个模型的字段：模式不会从模型跑到模型那里去。

浏览器只在用户为表单所针对的那个模型选了模式时才发送模式。表单对模式闭口不提，
写下来的模式就留着；表单说“由层来判断”，模式就被去掉。会话的模型守着自己的
模式：注册表里某个模型的模式不会落到它身上。

## 说 OpenAI 协议的中转站上的重排

`rerank()` 走的是 litellm，而 litellm 认得几个有重排的厂商：cohere、voyage、
jina、together，还有它自己名单上的其他厂商。一个说 OpenAI 协议的中转站不在其中：
litellm 会回答 `Unsupported provider: openai`。

DashScope 这一家的网关把自己的重排放在自己的另一张脸上：说 OpenAI 协议的那张脸
管聊天和嵌入，重排的那张脸管重排。层认得这两张脸，于是把这一家的重排送到有它
的那张脸上：

| 模型的地址 | 重排的地址 |
|---|---|
| `https://gateway.example.com/compatible-mode/v1` | `https://gateway.example.com/compatible-api/v1` |

这个重排的厂商是名字的家族说的那个：`qwen3-rerank` 的家族说的是 DashScope，不管
名字前面的前缀说什么。前缀说的是中转站的协议，家族说的是模型自己的厂商。

网关上的重排和其他调用一样走 litellm：同样的密钥，同样的重试，同样的花费。别的
地方的重排就留在原处：cohere 的重排还是去 cohere，还是去用户写的那个地址。

## 说 Anthropic 协议的那张脸没有嵌入

Anthropic 协议既没有嵌入也没有重排：litellm 还没发出去就回答
`Unmapped LLM provider for this endpoint`。DashScope 这一家里说这种协议给编程代理
用的网关，把它的嵌入留在说 OpenAI 协议的那张脸上：网关聊天的脸不是它嵌入的脸。

| 模型的地址 | 嵌入的地址 |
|---|---|
| `https://gateway.example.com/apps/anthropic` | `https://gateway.example.com/compatible-mode/v1` |

这样的模型的嵌入是用 OpenAI 协议在那张脸上调的，用的是条目的密钥：变的只有地址和
协议，密钥和模型的名字都不变。这样的模型的重排去重排的那张脸，和这一家网关的
重排都一样。

一个没有嵌入的协议上的嵌入，用层的话被拒绝，而不是用 litellm 的话：
`the Anthropic protocol has no embeddings: the model is called on the face that
speaks the OpenAI protocol`。重排也是这么说的。

## 测试

- `embed()` 每段文本返回一个向量，顺序就是文本的顺序，还有这次调用的花费。
- `rerank()` 返回厂商的文档，最好的在前，每个文档带着它的序号和分数。
- DashScope 这一家的网关上的重排去有它的那张脸，其他厂商的重排留在原处。
- 说 Anthropic 协议的网关上的嵌入去说 OpenAI 协议的那张脸，Anthropic 协议上的嵌入
  和重排用层的话被拒绝。
- 用的是厂商的密钥，不是另一个厂商的。
- 调用者的参数被拒绝：`input`、`query`、`documents`。
- 层的重试就是聊天的重试：重试也修不好的错误一次给出。
- `mode_of()` 说明一个模型做什么，表里没有的模型是聊天的，用户的说法胜过表。
- 嵌入模型的试跑真的调用它，报告说出有多少个向量。
- 层的家族认得嵌入模型的家族。

## 问题和答案

- **为什么不给嵌入模型一个自己的类？** 名字、地址、密钥和价格，对一个会回答的模型
  和一个做嵌入的模型是一样的。第二个类就是同一件事的第二套规则。
- **为什么用数据类，而不是 litellm 的回答？** litellm 的回答是厂商协议的一个模型：
  层不把它递出去，层递出去的是一个模型的使用者需要的东西——向量、文档、花费。
- **为什么花费在回答里，而不是一个事件里？** 层的事件是聊天的流式输出。嵌入里没有
  流：向量一次就到齐了，花费也就随着它们知道了。
- **为什么试跑要调用一个不回答的模型？** 因为试跑是一次真的调用：嵌入模型的问题是
  它称多重排模型的问题是它怎么排。不调用模型的试跑，对它什么也没说。
