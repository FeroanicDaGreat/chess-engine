import math
x = int(input("Please enter the signal power: "))
y = int(input("Please enter the noise power: "))
SNR = x/y
db = 10 * math.log10(SNR)
print(db)
