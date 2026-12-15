# 不会说话的模型

层调用的模型是会回答的：`litellm.completion`，带着代理的消息，带着会话的工具，
带着回答的流式输出。不会回答的模型——嵌入模型和重排模型——就在同一扇门后面，
而层没有打开这扇门。

这里写清楚要加什么，以及为什么是这个样子。

## 今天层做的事

层在调用之前先解析一个模型，而这一半对价格表里的每个模型都成立：

- 名字说明厂商（`openai/text-embedding-3-small`），名字的家族也说明厂商
  （`text-embedding-` → openai，等这条家族进了文件之后），厂商的地址同样说明
  （`api.cohere.com` → cohere）；
- 密钥来自设置、来自厂商的环境变量、来自层自己的文件；
- 价格是知道的：随 litellm 一起来的价格表里有 171 个嵌入模型和 41 个重排模型，
  连同它们的模式和价格。

缺的是调用本身。层只认 `litellm.completion`，别的都不认：

```python
# backends.py
return litellm.completion(model=self.model_name, messages=messages, **call_kwargs)
```

`litellm.embedding` 和 `litellm.rerank` 没有被包起来，`LiteLLMBackend` 也没有
任何一个方法能到它们那里。嵌入模型可以写进层的注册表、可以在层的页面上显示，
但层调不了它：调用者只能自己去够 litellm，然后自己去找密钥和地址。

试跑让这个缺口显形。`model-access check --test` 对模型说 你好，再让它调用一个
工具；嵌入模型两样都不做，报告说模型没有回答，却不说为什么。

## 要加什么

### 1. 后端上的两个调用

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

两个数据类，放在自己的模块里（`embeddings.py`）：

| 数据类 | 装的是什么 |
|---|---|
| `Embedding` | `vectors: list[list[float]]`、`cost: float`、`tokens: int` |
| `Reranking` | `results: list[Reranked]`、`cost: float`、`tokens: int` |
| `Reranked` | `index: int`、`score: float`、`document: str` |

向量是厂商的回答，顺序就是文本的顺序：调用者不该去猜哪个向量属于哪段文本。
重排是厂商的回答，最好的文档在最前面：厂商的顺序被保留下来，因为一个说得出
哪篇文档最好的重排模型，比一个只说每篇文档有多好的重排模型说得更多。

花费像聊天的花费一样记：数出回答的 token，查出模型的价格。没有价格的模型不
花钱——它的花费是不知道，不是零。

### 2. 重试、密钥和地址都是层自己的

这些调用走的是聊天走的同一扇门：同样的重试，同样的重试也修不好的错误，同样的
密钥（设置里的那个，没有就用厂商环境变量里的那个），同样的地址（模型自己的，
没有就用厂商的），同样的 litellm 别名文件。

聊天的重试原本在 `_open_stream` 里面，而它是关于流的。它被提成一个共用的工
具，聊天和嵌入都用它：这样重试也修不好的错误，对聊天和对嵌入都是一次给出。

调用者设置的参数是调用自己的参数：嵌入是 `input`，重排是 `query` 和 `documents`。
它们和 `messages`、`tools` 一样是保留的：代理自己设置它们，用户在 `model_kwargs`
里写它们，只会在运行时才把调用弄坏。

### 3. 一个模型是什么：聊天、嵌入还是重排

价格表说明一个模型做什么：每一条都有 `mode`。层读它：

```python
from models_access.prices import mode_of

mode_of("text-embedding-3-small")   # "embedding"
mode_of("rerank-v3.5")              # "rerank"
mode_of("gpt-4o")                   # "chat"
```

表里没有的模型是聊天的：层对一无所知的模型做的就是聊天。

试跑也读它。不会说话的模型不会被打招呼：报告说它是什么，而且是红的。

```
model: openai/text-embedding-3-small
provider: openai
the model does not answer: it embeds the texts
```

### 4. 层的家族认得不会说话的模型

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

### 5. 网关记下花费

`ModelGateway` 在后端前面，记着它花了什么。它加上这两个调用，也记下它们的花费：

```python
gateway = ModelGateway(LiteLLMBackend("openai/text-embedding-3-small"))
vectors = gateway.embed(["a text"])
gateway.total_cost       # 这次调用花了多少
gateway.total_tokens_in  # 这次调用的 token
```

## 不改的东西

- **注册表还是一个注册表。** 嵌入模型就是它的一个模型，有自己的地址和自己的密钥：
  没有新的东西要学。
- **页面写设置。** 它不调用嵌入，也不显示向量：一个向量是很多数字，而页面是设置
  的页面。
- **试跑还是一次聊天。** 它对模型说你好，再向它要一个工具。不会说话的模型会说出
  这一点来，而且是红的：模型的状态是上次试跑的回答，而嵌入模型的试跑是失败的。
- **命令不变。** `model-access check --model text-embedding-3-small` 说的还是今天
  说的那些：名字、厂商、地址、密钥。调用由拿了包的那份代码去做。

## 测试

- `embed()` 每段文本返回一个向量，顺序就是文本的顺序，还有这次调用的花费。
- `rerank()` 返回厂商的文档，最好的在前，每个文档带着它的序号和分数。
- 用的是厂商的密钥，不是另一个厂商的。
- 调用者的参数被拒绝：`input`、`query`、`documents`。
- 层的重试就是聊天的重试：重试也修不好的错误一次给出。
- `mode_of()` 说明一个模型做什么，表里没有的模型是聊天的。
- 嵌入模型的试跑说它不会回答，并且不去调用它。
- 层的家族认得嵌入模型的家族。

## 问题和答案

- **为什么不给嵌入模型一个自己的类？** 名字、地址、密钥和价格，对一个会回答的模型
  和一个做嵌入的模型是一样的。第二个类就是同一件事的第二套规则。
- **为什么用数据类，而不是 litellm 的回答？** litellm 的回答是厂商协议的一个模型：
  层不把它递出去，层递出去的是一个模型的使用者需要的东西——向量、文档、花费。
- **为什么花费在回答里，而不是一个事件里？** 层的事件是聊天的流式输出。嵌入里没有
  流：向量一次就到齐了，花费也就随着它们知道了。
- **为什么嵌入模型的试跑是失败的？** 因为试跑问一个问题、等一个回答，而嵌入模型
  没有回答可给。报告说这个模型是什么，而不是假装它失败了。
