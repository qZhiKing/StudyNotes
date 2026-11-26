# import math
# # Sigmoid
# def sigmoid(x):
#     return 1 / (1 + math.exp(-x))

# print(sigmoid(0))   # 0.5
# print(sigmoid(2))   # 约 0.8808
# print(sigmoid(-2))  # 约 0.1192

# # Relu
# def relu(x):
#     return max(0, x)

# print(relu(-3))  # 0
# print(relu(5))   # 5
# def relu(x):
#     return max(0, x)


# def neuron(x1, x2):
#     # Weights
#     w1 = 0.5
#     w2 = 1.5

#     # Bias
#     b = 1.0

#     # Weighted Sum
#     z = w1 * x1 + w2 * x2 + b

#     # Activation
#     output = relu(z)

#     return output


# result = neuron(2, 3)

# print(result)
# print(neuron(-10, 1))
# print(neuron(2, 3))
# print(neuron(10, -10))
import numpy as np

# 两个输入特征
x = np.array([2.0, 3.0])

# 两个神经元，每个神经元有两组权重
W = np.array([
    [0.5, 1.0],
    [1.5, -0.5]
])

# 每个神经元各自的 Bias
b = np.array([1.0, 0.0])

# Linear Calculation
z = W @ x + b

# Activation Function (ReLU)
a = np.maximum(0, z)

print("z:", z)
print("a:", a)