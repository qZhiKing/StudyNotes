# python 基础语法篇章

# 1. 基本变量
# age = 18
# user_name = "TOM"
# _total = 10000.00
# MAX_SIZE = 100000
# flag = True or False

# def say_hello(name):
#     print(f"Hello, {name}!")
# print(type(flag), type(age), type(user_name), type(_total), type(MAX_SIZE))
# print(f"User: {user_name}, Age: {age}, Total: {_total}")

# 元组
# my_tuple = ('abcd', 786, 2.23, 'runoob', 70.2)  # 避免使用 tuple 作为变量名
# tinytuple = (123, 'runoob')

# print(my_tuple)               # 输出完整元组
# print(my_tuple[0])            # 输出第一个元素：abcd
# print(my_tuple[1:3])          # 输出索引 1 和 2 的元素：(786, 2.23)
# print(my_tuple[2:])           # 输出从索引 2 开始的所有元素
# print(tinytuple * 2)          # 输出两次 tinytuple
# print(my_tuple + tinytuple)   # 连接两个元组

# # 字典

# my_dict = {'name': 'TOM', 'age': 18, 'gender': 'male'}
# my_dict1 = {'name': 'TOM', 'age': 18, 'gender': 'male'}
# print(my_dict == my_dict1)  # True
# print(my_dict['age'])                # 输出完整字典

# 数据类型转换
# age = 19 + _total
# print(float(age))

# a = 1 
# b = 2
# mylist = [1,2,3]
# list2 = [1,2,3]
# print(a == b, mylist == list2)  # True, True
# print(a in mylist)  # 判断 a 是否在 mylist 中
# print(b not in mylist)  # 判断 b 是否不在 mylist 中
# print(mylist.index(a))  # 获取 a 和 4 在 mylist 中的索引位置

# a = 1000
# b = 1000

# print(a == b)
# print(a is b)

# str1 = "Hello, World!"
# print(str1[0])          # 输出字符串中的第一个字符
# str1 = 'h'  # 尝试修改字符串中的第一个字符（会报错，因为字符串是不可变的）
# print(str1)

#!/usr/bin/python3

# import operator

# arr1 = [1,2]
# arr2 = [1,2]
# arr3 = [2,3]
# print(operator.eq(arr1, arr2))  # True
# print(operator.eq(arr1, arr3))  # False

# list = ['Google', 'Runoob', 1997, 2000]

# # print ("第三个元素为 : ", list[2])
# list[2] = 2001
# # print ("更新后的第三个元素为 : ", list[2])

# list1 = ['Google', 'Runoob', 'Taobao']
# list1.append('Baidu')
# # print ("更新后的列表 : ", list1)

# for x in list1:
#     print(x, end="\n")

_x = [1, 2, 3, 4, 5]
_y = [3, 6, 9, 12, 15]
_sum = sum(
  x + y
  for x, y in zip(_x, _y)
) / len(_x)
print(_sum)