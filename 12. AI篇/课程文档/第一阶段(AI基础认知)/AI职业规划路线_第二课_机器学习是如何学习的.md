# 第二节课：机器学习是如何学习的？

## 本节学习目标

学完本节课后，你应该能够：

- 理解机器学习通过数据学习规律的基本过程
- 解释 Dataset、Sample、Feature、Label
- 理解模型、参数（Weight、Bias）和预测值
- 解释 Loss（损失函数）与 MSE
- 理解 Gradient Descent（梯度下降）的基本原理
- 区分 Training（训练）和 Inference（推理）
- 理解 Epoch、训练集、验证集、测试集及泛化能力
- 能运行一个简单的 Python 线性回归训练程序

---

## 1. 机器学习的基本思想

传统软件主要由开发者编写明确规则：

> 输入数据 → 编写好的规则 → 输出结果

机器学习则让模型从数据中寻找规律：

> 数据 + 学习算法 → 模型 → 对新数据进行预测

举例：假设我们想预测房屋价格。

传统方式可能需要人工编写许多规则：房屋面积多少、房间数多少、位于哪个区域等。

机器学习的方式是提供历史房屋数据（面积与对应价格），让算法学习这些因素与价格之间的关系。

## 2. Dataset、Sample、Feature、Label

### Dataset（数据集）
用于机器学习的数据集合。通常由大量样本组成。

### Sample（样本）
数据集中的一条数据记录。例如，一套房屋的数据就是一个 Sample。

### Feature（特征）
模型用来做预测的输入信息。例如房屋面积、卧室数量、房龄等。

### Label（标签）
训练时希望模型预测出来的正确答案。例如房屋实际售价。

简单数据集：

| 面积（Feature） | 价格（Label） |
|---:|---:|
| 50 | 100 |
| 80 | 160 |
| 100 | 200 |
| 120 | 240 |

这里面积是 Feature，价格是 Label。模型通过多个样本学习面积与价格之间的规律。

## 3. Model（模型）：一个数学函数

在机器学习中，可以把模型理解成一个数学函数：

\[
\hat y = f(x; \theta)
\]

- `x`：输入特征
- `ŷ`：模型预测结果（读作 y-hat）
- `θ`：模型参数

本课先从最简单的线性模型开始：

\[
\hat y = wx + b
\]

其中：

- `w`（Weight，权重）：控制输入 `x` 对预测值的影响程度
- `b`（Bias，偏置）：调整模型整体的基准位置
- `ŷ`：预测值

例如，如果模型学到 `w = 2`、`b = 0`，则预测公式为 `ŷ = 2x`。输入 `x = 5`，预测值就是 `10`。

> Weight 和 Bias 是模型需要从训练数据中学习的参数（Parameters）。

## 4. Training（训练）与 Inference（推理）

### Training（训练）

训练阶段会提供输入特征和正确答案（Label）。模型先做预测，再计算预测与真实答案的差距，并调整参数，让预测越来越准确。

流程：

1. 输入训练数据 Feature
2. 模型计算预测值 Prediction
3. 将 Prediction 与真实 Label 比较
4. 计算 Loss（损失）
5. 根据梯度调整参数
6. 重复上述过程

### Inference（推理）

推理阶段使用已经训练好的模型，对新的输入进行预测。

推理时通常只需要输入 Feature，不需要真实 Label。

| 阶段 | 是否需要 Label | 主要目的 |
|---|---|---|
| Training | 需要（监督学习的情境下） | 学习、调整参数 |
| Inference | 不需要 | 使用学好的模型进行预测 |

## 5. Loss（损失函数）

Loss 用来衡量模型预测与真实答案之间的差距。

假设真实值 `y = 10`，预测值 `ŷ = 7`：

\[
\hat y - y = 7 - 10 = -3
\]

平方误差：

\[
(\hat y-y)^2 = (7-10)^2 = 9
\]

Loss Function（损失函数）把误差转化为一个用于衡量模型表现的数值。训练的目标通常是尽可能降低 Loss。

### Mean Squared Error（MSE，均方误差）

对于 n 个样本：

\[
MSE = \frac{1}{n}\sum_{i=1}^{n}(\hat y_i-y_i)^2
\]

例如，真实值为 `[10, 20]`，预测值为 `[8, 23]`：

\[
MSE = \frac{(8-10)^2 + (23-20)^2}{2} = \frac{4 + 9}{2} = 6.5
\]

MSE 越小，通常表示预测值整体越接近真实值（但是否适合某任务还要结合数据与评价目标判断）。

## 6. Gradient Descent（梯度下降）

模型一开始的参数通常并不理想。我们需要一个方法逐步调整参数，让 Loss 降低。

可以把 Loss 想象成一座山的高度。我们的目标是找到较低的位置：

- Gradient（梯度）指示函数在当前位置变化最快的方向及变化率
- Gradient Descent（梯度下降）沿着梯度的反方向更新参数
- Learning Rate（学习率）决定每一步更新的幅度

参数更新公式：

\[
w_{new} = w - \eta \frac{\partial L}{\partial w}
\]

\[
b_{new} = b - \eta \frac{\partial L}{\partial b}
\]

其中：

- `L`：Loss
- `∂L/∂w`：Loss 对 Weight 的偏导数，表示改变 Weight 时 Loss 在局部如何变化
- `∂L/∂b`：Loss 对 Bias 的偏导数
- `η`（Eta）：Learning Rate（学习率）

### Learning Rate（学习率）

学习率控制每次参数更新的步幅。

- 太小：更新幅度很小，训练可能很慢
- 合适：通常能较稳定地降低 Loss
- 太大：可能跨过较好的位置、来回震荡，甚至导致 Loss 发散

学习率不是一个固定的通用值，需要结合模型、数据、优化器与训练表现选择或调参。

常见尝试值可以是 `0.0001`、`0.001`、`0.01`、`0.05` 等，但这些只是候选值，不是万能答案。

## 7. Python：从零实现一个简单线性回归

下面的代码使用 Python 列表与循环，实现一个简单的线性模型训练过程，不依赖机器学习框架。

```python
# 训练数据
x_train = [1, 2, 3, 4, 5]
y_train = [2, 4, 6, 8, 10]

# 初始化参数
w = 0.0
b = 0.0

# 超参数
learning_rate = 0.01
epochs = 1000

n = len(x_train)

for epoch in range(epochs):
    dw = 0.0
    db = 0.0
    total_loss = 0.0

    # Forward Pass：预测与计算误差
    for x, y in zip(x_train, y_train):
        y_pred = w * x + b
        error = y_pred - y

        total_loss += error ** 2
        dw += 2 * error * x
        db += 2 * error

    # 对样本梯度取平均（与平均 MSE 对应）
    dw /= n
    db /= n
    total_loss /= n

    # Gradient Descent：更新参数
    w -= learning_rate * dw
    b -= learning_rate * db

    # 打印训练过程
    if epoch % 100 == 0:
        print(
            f"Epoch {epoch:4d} | "
            f"w={w:.4f} | b={b:.4f} | "
            f"loss={total_loss:.6f}"
        )

print("\nTraining finished!")
print(f"Final w: {w}")
print(f"Final b: {b}")

# Inference：用训练好的模型预测新数据
x_new = 10
y_pred = w * x_new + b
print(f"Prediction for x={x_new}: {y_pred}")
```

### 代码理解

- `w`、`b`：模型参数，训练过程中不断调整
- `learning_rate`：每次更新参数时的步幅
- `epochs`：完整遍历训练数据并进行一次参数更新的次数
- `y_pred = w * x + b`：Forward Pass（前向计算）
- `error = y_pred - y`：预测与真实值之间的误差
- `dw`、`db`：累积梯度
- `w -= learning_rate * dw`：根据梯度下降更新参数
- 最终训练完成后，使用学到的 `w` 和 `b` 做推理

在这个例子中，训练数据遵循 `y = 2x`，因此模型理想情况下会学到 `w ≈ 2`、`b ≈ 0`。输入 `x = 10` 时，预测结果应接近 `20`。

## 8. Epoch、训练集、验证集、测试集

### Epoch
一个 Epoch 表示模型完整遍历一次训练数据集。

例如训练集有 1000 条样本：

- 训练 1 Epoch：模型处理完这 1000 条训练样本一次
- 训练 10 Epoch：模型完整处理训练集 10 次

Epoch 数量并非越多越好。训练过久可能出现 Overfitting（过拟合）。

### 数据集划分

| 数据集 | 用途 |
|---|---|
| Training Set（训练集） | 用来训练模型、学习参数 |
| Validation Set（验证集） | 用于选择模型、调整超参数、监控训练效果 |
| Test Set（测试集） | 在最终评估时估计模型对未见数据的表现 |

测试集应尽量保持独立，避免在调参过程中反复利用它，导致评估结果偏乐观。

## 9. Generalization（泛化能力）与 Overfitting（过拟合）

### 泛化能力

模型不仅要记住训练数据，更应该能对从未见过的新数据做出合理预测。

### 过拟合

模型在训练数据上表现很好，但在新的数据上表现差。可以类比学生背熟了练习题答案，却无法解决换了形式的题目。

常见迹象：

- Training Loss 持续降低
- Validation Loss 开始升高或明显高于 Training Loss
- 模型对训练样本表现很好，对新样本却不稳定

## 10. 本节核心概念速记

| 概念 | 简要解释 |
|---|---|
| Dataset | 数据集 |
| Sample | 单条样本 |
| Feature | 输入特征 |
| Label | 监督学习中的目标答案 |
| Model | 根据输入产生预测的数学函数 |
| Weight | 模型参数，控制特征影响 |
| Bias | 模型参数，调整基准 |
| Training | 使用数据学习、更新模型参数 |
| Inference | 使用已训练模型做预测 |
| Loss | 衡量预测与真实答案的差距 |
| MSE | 平方误差的平均值 |
| Gradient | Loss 对参数的局部变化率 |
| Gradient Descent | 沿梯度反方向更新参数以降低 Loss |
| Learning Rate | 控制每次参数更新的幅度 |
| Epoch | 完整遍历训练数据一次 |
| Validation Set | 用于训练过程中的模型/超参数选择 |
| Test Set | 用于最终评估 |
| Overfitting | 训练数据表现好，未见数据表现差 |

## 11. 课后练习

### 理论题

1. Feature 和 Label 的区别是什么？请用一个你熟悉的业务场景举例。
2. Weight 与 Bias 分别影响模型的什么？
3. Loss Function 为什么重要？如果没有 Loss，训练过程会遇到什么困难？
4. Gradient Descent 如何利用梯度调整参数？
5. Learning Rate 太大、太小分别可能出现什么问题？
6. Training 与 Inference 的区别是什么？
7. Epoch 是什么？为什么 Epoch 不是越多越好？
8. Training Set、Validation Set、Test Set 分别有什么作用？
9. 什么是 Overfitting？模型为什么不能只追求训练集上的低 Loss？

### 实践题

1. 运行上面的 Python 程序，观察 `w`、`b` 与 `loss` 如何变化。
2. 将训练数据中的 `y_train` 改为：

   ```python
   y_train = [3, 6, 9, 12, 15]
   ```

   重新训练，观察模型是否学到 `w ≈ 3`、`b ≈ 0`。
3. 尝试不同的 `learning_rate`（例如 `0.001`、`0.01`、`0.05`），比较训练速度与稳定性。
4. 尝试减少或增加 `epochs`，观察训练不足与过度训练的可能迹象。

---

## 本节一句话总结

> 机器学习训练的核心过程是：模型先预测、通过 Loss 衡量错误，再利用 Gradient Descent 调整参数，反复迭代，让模型从数据中学习规律，并希望具备对新数据的泛化能力。
