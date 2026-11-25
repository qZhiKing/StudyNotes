# 模型学习
# 训练数据
x_train = [1, 2, 3, 4, 5]
y_train = [3, 6, 9, 12, 15]

# 初始化模型参数
w = 0.0
b = 0.0

# 超参数
learning_rate = 0.01
epochs = 1000

# 模型预测
def predict(x):
    return w * x + b

# 训练
for epoch in range(epochs):

    # 1. 计算当前模型预测
    predictions = [predict(x) for x in x_train]

    # 2. 计算 Loss（MSE）
    loss = sum(
        (pred - y) ** 2
        for pred, y in zip(predictions, y_train)
    ) / len(x_train)

    # 3. 计算梯度
    dw = sum(
        2 * (pred - y) * x
        for pred, y, x in zip(predictions, y_train, x_train)
    ) / len(x_train)

    db = sum(
        2 * (pred - y)
        for pred, y in zip(predictions, y_train)
    ) / len(x_train)

    # 4. 更新参数（梯度下降）
    w = w - learning_rate * dw
    b = b - learning_rate * db

    # 打印训练过程
    if epoch % 100 == 0:
        print(
            f"Epoch: {epoch}, "
            f"Loss: {loss:.6f}, "
            f"w: {w:.4f}, "
            f"b: {b:.4f}"
        )

# 训练完成
print("\nTraining completed!")
print(f"Final w: {w:.4f}")
print(f"Final b: {b:.4f}")

# 使用训练好的模型预测新数据
new_x = 10
result = predict(new_x)

print(f"Prediction for x={new_x}: {result:.4f}")
