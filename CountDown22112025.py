x = int(input("Enter a natural number "))
def countdown(n):
    if n<=0:
        print("Blast Off!")
    else:
        print(n)
        countdown(n-1)
countdown(x)