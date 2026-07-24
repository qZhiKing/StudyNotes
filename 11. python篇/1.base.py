# python 基础语法篇章

# 1. 基本变量
age = 18
user_name = "TOM"
_total = 10000.00
MAX_SIZE = 100000
flag = True or False

def say_hello(name):
    print(f"Hello, {name}!")
# print(type(flag), type(age), type(user_name), type(_total), type(MAX_SIZE))
# print(f"User: {user_name}, Age: {age}, Total: {_total}")

# 元组
my_tuple = ('abcd', 786, 2.23, 'runoob', 70.2)  # 避免使用 tuple 作为变量名
tinytuple = (123, 'runoob')

# print(my_tuple)               # 输出完整元组
# print(my_tuple[0])            # 输出第一个元素：abcd
# print(my_tuple[1:3])          # 输出索引 1 和 2 的元素：(786, 2.23)
# print(my_tuple[2:])           # 输出从索引 2 开始的所有元素
# print(tinytuple * 2)          # 输出两次 tinytuple
# print(my_tuple + tinytuple)   # 连接两个元组

# # 字典

# my_dict = {'name': 'TOM', 'age': 18, 'gender': 'male'}
# print(my_dict['age'])                # 输出完整字典

# 数据类型转换
age = 19 + _total
print(float(age))