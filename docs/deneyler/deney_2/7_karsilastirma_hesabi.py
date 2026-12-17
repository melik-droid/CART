# Expected completion with the MEASURED joint recovery (token interleaving, cap 3000, iterated)
from math import comb
J={0:1,1:.949,2:.913,3:.889,4:.855,5:.820}            # k=4 interpolated
pk={1:.949,2:.941,3:.944,4:.932,5:.920}
def joint(k): return J.get(k,max(0,.82-.035*(k-5)))   # k>5 extrapolated
LM=28;FAIL=41.5;RTT=600
def row(n,par,q):
    B=lambda k,m=n:comb(m,k)*q**k*(1-q)**(m-k)
    tcp=B(0); g=lambda m:(1-q)**m+m*q*(1-q)**(m-1)
    if par==1: fec=g(n+1)
    else: a=n//2; fec=g(a+1)*g(n-a+1)
    rs=sum(comb(n+par,i)*q**i*(1-q)**(n+par-i) for i in range(par+1))
    c=sum(B(k)*joint(k) for k in range(n+1))
    extra=sum(B(k)*(LM*(1 if k==1 else 1.2)+FAIL*k*(1-pk.get(k,.9))) for k in range(1,n+1))
    f=lambda x:300+(1-x)*RTT
    return [round(100*x) for x in(tcp,fec,rs,c)],[round(v) for v in(f(tcp),f(fec),f(rs),f(c)+extra)]
for n,par in((25,2),(17,1)):
    print("packets",n,"parity",par,"[tcp, xor, rs, cart]")
    for q in(.01,.02,.05,.1): print(" ",q,*row(n,par,q))
print("budget: digests/parity", {n:round(4*n/56,2) for n in(17,25)}, "false accept cap3000",3000/2**32)
