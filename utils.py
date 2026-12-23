import math

def tuple_difference(tuple_1, tuple_2):
    return tuple(map(lambda i, j: i - j, tuple_1, tuple_2))

def tuple_norm(tuple):
    return sum([(i * i) for i in list(tuple)]) / math.pow(len(tuple), 2)
