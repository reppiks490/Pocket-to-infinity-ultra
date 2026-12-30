from .core import kernel

@kernel
def zero_vector(n):
    out=[]
    for i in range(n):out.append(0)
    return out

@kernel
def zero_matrix(n,d):
    out=[]
    for i in range(n):out.append(zero_vector(d))
    return out
