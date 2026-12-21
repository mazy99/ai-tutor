# Учебная попытка с двумя намеренными ошибками
values = [42, 48, 52, 46, 50]
mean = sum(values)/len(values)
variance = sum((x-mean)**2 for x in values)/(len(values)-1)
count = sum(x >= 48 for x in values)
print(mean, variance, count)
